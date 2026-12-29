import math
import csv
import sys
import random
from pathlib import Path
from datetime import datetime

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader
from torchvision.transforms import v2 as transforms
from torchvision.utils import save_image

if not __package__ or __package__ in ("train", "test"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ai.args.args_unet import main_args
from ai.models.unet import build_model
from ai.utils import WeatherDataset
from ai.utils.logger import setup_logger
from ai.utils.metrics import psnr,ssim
from ai.utils.checkpoint import save_checkpoint, resume_checkpoint, load_pretrained
from ai.utils.weather_report import WeatherReport, weather_names


def manage_path(args):
    # Start in root
    root = Path(__file__).resolve().parents[1]
    if args.colab:
        root = Path("/content/drive/MyDrive/TeamDetection")
        if not root.is_dir():
            raise FileNotFoundError(f"Please mount Google Drive: {root}")
    
    # Dataset
    data_dir = root / args.data_dir
    orig_dir = root / args.orig_dir
    if args.dummy:
        data_dir = root / args.dummy_dir / "total"
        orig_dir = root / args.dummy_dir / "orig"
        
    # Weights    
    if args.resume:
        args.resume = str(root / args.resume)
    if args.pretrained:
        args.pretrained = str(root / args.pretrained)
        
    for path in (data_dir, orig_dir, args.resume, args.pretrained):
        if path and not Path(path).exists():
            raise FileNotFoundError(f"FileNotFound: {path}")
    
    # Results
    run = args.run_name or datetime.now().strftime(f"{args.model}_%Y%m%d_%H%M")
    train_dir = root / args.save_path / run / "train"
    checkpoint_dir = train_dir / "weights"
    
    checkpoint_dir.mkdir(parents=True, exist_ok=False)
    
    return run, data_dir, orig_dir, train_dir, checkpoint_dir

def save_results(path, row):
    is_new = not path.exists()
    with path.open("a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f,fieldnames=row.keys())
        if is_new:
            writer.writeheader()
        writer.writerow(row)

def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def main():
    #----------------------------
    # 1. Device
    #----------------------------
    parser = main_args()
    args = parser.parse_args()
    
    run, data_dir, orig_dir, train_dir, checkpoint_dir = manage_path(args)
    
    logger = setup_logger(str(train_dir))
    logger.info(f"Checkpoints: {checkpoint_dir} | Results: {train_dir}")
    logger.info(args)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Device: {device}")
    
    #seed
    set_seed(args.seed)
    
    #-----------------------------
    # 2. Data Processing
    #-----------------------------
    
    ## for ablation study with normalize !!!
    # normalize = transforms.Normalize(mean=[0.479293, 0.462307, 0.418472], std=[0.255433, 0.238714, 0.232585])
    # train_transform = transforms.Compose([transforms.RandomResizedCrop(224), transforms.RandomHorizontalFlip(), transforms.ToTensor(), normalize])
    # val_transform   = transforms.Compose([transforms.Resize(256), transforms.CenterCrop(224), transforms.ToTensor(), normalize])
    
    train_transform = transforms.Compose([transforms.ToImage(),
                                          transforms.RandomCrop(224, pad_if_needed=True), 
                                          transforms.RandomHorizontalFlip(),
                                          transforms.RandomVerticalFlip(), 
                                          transforms.ToDtype(torch.float32, scale=True)])
    val_transform   = transforms.Compose([transforms.ToImage(),
                                          transforms.ToDtype(torch.float32, scale=True)])
    
    
    names = weather_names(data_dir, args.num_classes)
    logger.info(f"names: {names}")
    train_dataset = WeatherDataset(root=data_dir, orig = orig_dir, split="train", transform=train_transform)
    val_dataset   = WeatherDataset(root=data_dir, orig = orig_dir, split="valid", transform=val_transform)
    
    #-----------------------------
    # 3. Data Loader
    #-----------------------------
    train_loader = DataLoader(train_dataset, batch_size=args.batch_size, shuffle=True,  num_workers = args.workers, pin_memory=False)
    val_loader   = DataLoader(val_dataset,   batch_size=1,               shuffle=False, num_workers = args.workers, pin_memory=False)
    
    #-----------------------------
    # 4. Load Model
    #-----------------------------
    model = build_model(args.model, base=args.base, num_classes=args.num_classes)
    model.to(device)
    logger.info(model)
    
    #-----------------------------
    # 5. Criterion / Optimizer
    #-----------------------------
    criterion_rec = nn.L1Loss()
    criterion_cls = nn.CrossEntropyLoss()
    
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    
    # Pretrained / Resume checkpoint
    start_epoch = 0
    best_psnr = float("-inf")
    
    if args.resume or args.pretrained:
        previous = torch.load(args.resume or args.pretrained, map_location="cpu", weights_only=True)
        if "weather_names" not in previous:
            logger.warning("Legacy checkpoint: verify label order manually")
        elif previous["weather_names"] != names:
            raise ValueError("Checkpoint weather label order mismatch")
        del previous
            
    if args.resume:
        start_epoch, best_psnr = resume_checkpoint(model, optimizer, args.resume, device)
        logger.info(f"Checkpoint loaded: {args.resume}")
        logger.info(f"Resume epoch: {start_epoch}")
        logger.info(f"Best PSNR: {best_psnr:.4f}")
        
    elif args.pretrained:
        load_pretrained(model, args.pretrained, device)
        
    #-----------------------------
    # 6. Training / Validation
    #-----------------------------
    for epoch in range(start_epoch, args.epochs):
        logger.info(f"\nEpoch[{epoch+1}/{args.epochs}]")
        
        # train
        train_loss, train_psnr, train_acc = train(train_loader, model, criterion_rec, criterion_cls, optimizer, device, logger, args.alpha)
        
        # val
        report = WeatherReport(names)
        val_loss,   val_psnr, val_ssim, val_acc = validate(val_loader, model, criterion_rec, criterion_cls, device, logger, args.alpha, report=report)
        
        # metric
        macro_f1 = None
        if val_acc is not None:
            macro_f1 = report.summary()["macro_f1"]
            logger.info(f"Val Macro F1: {macro_f1:.4f}")
        
        train_log = (f"Train Loss : {train_loss:.4f} | "f"PSNR : {train_psnr:.2f}")
        val_log   = (f"Val Loss : {val_loss:.4f} | "f"PSNR : {val_psnr:.2f} | "f"SSIM : {val_ssim:.4f}")

        if train_acc is not None:
            train_log += f" | Acc : {train_acc:.2f}%"

        if val_acc is not None:
            val_log += f" | Acc : {val_acc:.2f}%"

        logger.info(train_log)
        logger.info(val_log)
        
        save_results(train_dir / "results.csv",{
            "epoch": epoch + 1,
            "train_loss": train_loss, "train_psnr": train_psnr, "train_acc": train_acc,
            "val_loss": val_loss, "val_psnr": val_psnr, "val_ssim": val_ssim,
            "val_acc": val_acc, "val_macro_f1": macro_f1})
        
        #-----------------------------
        # 7. Save checkpoint
        #-----------------------------
        is_best = val_psnr > best_psnr
        if is_best:
            best_psnr = val_psnr

            log = (f"Best Model | Epoch : {epoch + 1} | "
                   f"PSNR : {best_psnr:.2f} | "
                   f"SSIM : {val_ssim:.4f}")

            if val_acc is not None:
                log += f" | Acc : {val_acc:.2f}%"
                report.save(train_dir / "best_epoch", run=run, epoch=epoch+1, 
                            model=args.model, loss=val_loss, 
                            psnr=val_psnr, ssim=val_ssim, accuracy=val_acc)
                
            logger.info(log)
            
        save_checkpoint({
                "epoch"        : epoch + 1,
                "model_name"   : args.model,
                "run_id"       : run,
                "weather_names": names,
                "base"         : args.base,
                "alpha"        : args.alpha,
                "num_classes"  : args.num_classes,
                "model"        : model.state_dict(),
                "optimizer"    : optimizer.state_dict(),
                "best_psnr"    : best_psnr,
                "psnr"         : val_psnr,
                "ssim"         : val_ssim,
                "acc"          : val_acc,
                "macro_f1"     : macro_f1,
                "loss"         : val_loss
                }, is_best, checkpoint_dir)
    
    logger.info(f"Final PSNR: {best_psnr}")   

# ================================================================
# Forward / Loss
# ================================================================
def compute_loss(model, images, clean_images, targets, criterion_rec, criterion_cls, alpha):
    h, w = images.shape[-2:]
    
    x = F.pad(images, (0, -w % 16, 0, -h % 16), mode="replicate")
        
    # Forward
    restored_images, m = model(x)
    restored_images = restored_images[..., :h, :w]
    
    # Restoration Loss
    restore_loss = criterion_rec(restored_images, clean_images)

    loss           = restore_loss
    class_loss     = None
    weather_logits = None

    # Classification Loss
    if hasattr(model, "classification_head"):
        weather_logits = model.classification_head(m)
        class_loss     = criterion_cls(weather_logits, targets)

        loss = restore_loss + alpha * class_loss

    return restored_images, weather_logits, restore_loss, class_loss, loss

# ================================================================
# Train
# ================================================================
def train(train_loader, model, criterion_rec, criterion_cls, optimizer, device, logger, alpha):
    # Train mode(Dropout, BatchNorm)
    model.train()
    
    total_loss = 0.0
    total_psnr = 0.0
    correct    = 0
    total      = 0
    log_interval = math.ceil(len(train_loader) / 10)
    
    for batch_idx, (images, clean_images, targets) in enumerate(train_loader):
        # Data를 GPU로 이동
        images       = images.to(device, non_blocking=True)
        clean_images = clean_images.to(device, non_blocking=True)
        targets      = targets.to(device, non_blocking=True)

        # Initialize gradients
        optimizer.zero_grad()
        
        # Forward
        restored_images, weather_logits, restore_loss, class_loss, loss = compute_loss(
            model, images, clean_images, targets, criterion_rec, criterion_cls, alpha)
        
        # Backward & update
        loss.backward()
        optimizer.step()
        
        # Metric
        with torch.no_grad():
            batch_size = images.size(0)
            batch_psnr = sum(psnr(restored_images, clean_images))

            total_loss += loss.item() * batch_size
            total_psnr += batch_psnr
            total      += batch_size

            if weather_logits is not None:
                predicted     = weather_logits.argmax(dim=1)
                batch_correct = predicted.eq(targets).sum().item()
                batch_acc     = 100.0 * batch_correct / batch_size

                correct += batch_correct

        batch_psnr = batch_psnr / batch_size
        
        log = (
            f"Train [{total}/{len(train_loader.dataset)}] | "
            f"Total Loss : {loss.item():.4f} | "
            f"Restore Loss : {restore_loss.item():.4f} | "
            f"PSNR : {batch_psnr:.2f}")

        if class_loss is not None:
            log += (
                f" | Class Loss : {class_loss.item():.4f}"
                f" | Acc : {batch_acc:.2f}%")
        if (batch_idx + 1) % log_interval == 0 or (batch_idx + 1) == len(train_loader):
            logger.info(log)
        
    average_loss = total_loss / total
    average_psnr = total_psnr / total
    accuracy = 100.0 * correct / total if hasattr(model, "classification_head") else None
    
    return average_loss, average_psnr, accuracy

# ================================================================
# Validation
# ================================================================
def validate(val_loader, model, criterion_rec, criterion_cls, device, logger, alpha, report=None, restore_dir=None):
    # Eval mode(Dropout, BatchNorm)
    model.eval()
    
    total_loss = 0.0
    total_psnr = 0.0
    total_ssim = 0.0
    correct    = 0
    total      = 0
    log_interval = math.ceil(len(val_loader) / 10)
    
    # Validation doesn't need gradients
    with torch.no_grad():
        for batch_idx, (images, clean_images, targets) in enumerate(val_loader):
            # data를 gpu로 이동
            images       = images.to(device, non_blocking=True)
            clean_images = clean_images.to(device, non_blocking=True)
            targets      = targets.to(device, non_blocking=True)
            
            # Forward / Loss
            restored_images, weather_logits, restore_loss, class_loss, loss = compute_loss(
                model, images, clean_images, targets,criterion_rec, criterion_cls, alpha)
            
            # Metrics
            if restore_dir is not None:
                for i, restored_image in enumerate(restored_images):
                    image_path = val_loader.dataset.samples[total + i][0]
                    weather = image_path.parent.parent.name
                    
                    image_dir = restore_dir / "test" / weather / "images"
                    image_dir.mkdir(parents=True, exist_ok=True)
                    
                    save_image(restored_image, image_dir / f"{image_path.stem}.png")
            
            batch_size = images.size(0)
            
            psnr_values = psnr(restored_images, clean_images)
            ssim_values = ssim(restored_images, clean_images)
            
            batch_psnr = sum(psnr_values)
            batch_ssim = sum(ssim_values)

            total_loss += loss.item() * batch_size
            total_psnr += batch_psnr
            total_ssim += batch_ssim
            total      += batch_size

            if weather_logits is not None:
                predicted     = weather_logits.argmax(dim=1)
                batch_correct = predicted.eq(targets).sum().item()
                batch_acc     = 100.0 * batch_correct / batch_size

                correct += batch_correct
                
                if report is not None:
                    report.update(targets.tolist(), predicted.tolist(), psnr_values, ssim_values)
                
                        
            batch_psnr = batch_psnr / batch_size
            batch_ssim = batch_ssim / batch_size
            
            log = (
                f"Val [{total}/{len(val_loader.dataset)}] | "
                f"Total Loss : {loss.item():.4f} | "
                f"Restore Loss : {restore_loss.item():.4f} | "
                f"PSNR : {batch_psnr:.2f} | "
                f"SSIM : {batch_ssim:.4f}"
            )

            if class_loss is not None:
                log += (
                    f" | Class Loss : {class_loss.item():.4f}"
                    f" | Acc : {batch_acc:.2f}%"
                )
            if (batch_idx + 1) % log_interval == 0 or (batch_idx + 1) == len(val_loader):
                logger.info(log)
            
            
    average_loss = total_loss / total
    average_psnr = total_psnr / total
    average_ssim = total_ssim / total
    accuracy = 100.0 * correct / total if hasattr(model, "classification_head") else None
        
    return average_loss, average_psnr, average_ssim, accuracy

# ================================================================
# Restore
# ================================================================
@torch.no_grad()
def restore(model, images, device):

    model.eval()
    images = images.to(device)
    restored_images, m = model(images)
    weather_labels = None

    if hasattr(model, "classification_head"):
        weather_logits = model.classification_head(m)
        weather_labels = weather_logits.argmax(dim=1)

    return restored_images, weather_labels

if __name__ == "__main__":
    main()