import random
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

from torch.utils.data import DataLoader
from torchvision.transforms import v2 as transforms


from args import main_args
from models import *

from utils import WeatherDataset
from utils.logger import setup_logger
from utils.metrics import psnr,ssim
from utils.checkpoint import save_checkpoint, resume_checkpoint, load_pretrained

def create_dummy_image():

    image = Image.new("RGB", (512, 512), "white")
    draw = ImageDraw.Draw(image)

    for row in range(8):
        for col in range(8):

            x = col * 64
            y = row * 64

            color = (row * 30, col * 30, 150)

            draw.rectangle(
                (x, y, x + 63, y + 63),
                fill=color,
                outline="white"
            )

            draw.text(
                (x + 20, y + 25),
                f"{row},{col}",
                fill="white"
            )

    # Clean Image
    clean_image = image.copy()

    # Dummy Fog Image
    fog = Image.new("RGB", image.size, "white")
    image = Image.blend(image, fog, alpha=0.4)

    return image, clean_image


def main():
    #----------------------------
    # 1. Device
    #----------------------------
    parser = main_args()
    args = parser.parse_args()
    logger = setup_logger(args.save_path)
    logger.info(args)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Device: {device}")

    #seed
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)

    #-----------------------------
    # 2. Data Processing
    #-----------------------------
    data_dir = Path(__file__).resolve().parent / args.data_dir
    orig_dir = Path(__file__).resolve().parent / args.orig_dir
    
    
    
    ## for ablation study with normalize
    # normalize = transforms.Normalize(mean=[0.479293, 0.462307, 0.418472], std=[0.255433, 0.238714, 0.232585])
    # train_transform = transforms.Compose([transforms.RandomResizedCrop(224), transforms.RandomHorizontalFlip(), transforms.ToTensor(), normalize])
    # val_transform   = transforms.Compose([transforms.Resize(256), transforms.CenterCrop(224), transforms.ToTensor(), normalize])
    
    
    train_transform = transforms.Compose([transforms.ToImage(),
                                          transforms.RandomCrop(224, pad_if_needed=True), 
                                          transforms.RandomHorizontalFlip(),
                                          transforms.RandomVerticalFlip(), 
                                          transforms.ToDtype(torch.float32, scale=True)])
    val_transform   = transforms.Compose([transforms.ToImage(),
                                          transforms.Resize((224,224)),
                                          transforms.ToDtype(torch.float32, scale=True)])
    
    
           
    train_dataset = WeatherDataset(root=data_dir, orig = orig_dir, split="train", transform=train_transform)
    val_dataset   = WeatherDataset(root=data_dir, orig = orig_dir, split="val",   transform=val_transform)
    test_dataset  = WeatherDataset(root=data_dir, orig = orig_dir, split="test",  transform=val_transform)
    
    #-----------------------------
    # 3. Data Loader
    #-----------------------------
    train_loader = DataLoader(train_dataset, batch_size=args.batch_size, shuffle=True,  num_workers = args.workers, pin_memory=False)
    val_loader   = DataLoader(val_dataset,   batch_size=args.batch_size, shuffle=False, num_workers = args.workers, pin_memory=False)
    test_loader  = DataLoader(test_dataset,  batch_size=args.batch_size, shuffle=False, num_workers = args.workers, pin_memory=False)
    
    #-----------------------------
    # 4. Load Model
    #-----------------------------
    model = build_model(args.name, base=args.base)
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
    
        train_loss, train_psnr, train_acc       = train(train_loader, model, criterion_rec, criterion_cls, optimizer, device, logger, args.alpha)
        val_loss,   val_psnr, val_ssim, val_acc = validate(val_loader, model, criterion_rec, criterion_cls, device, logger, args.alpha)
                
        logger.info(f"Train Loss: {train_loss:.4f} | " f"Train Acc : {train_acc:.2f} | " f"Train PSNR : {train_psnr:.2f}")
        logger.info(f"Val Loss  : {val_loss  :.4f} | " f"Val Acc   : {val_acc  :.2f} | " f"Val PSNR   : {val_psnr  :.2f} | " f"Val SSIM   : {val_ssim:.2f}")
                    
        
        #-----------------------------
        # 7. Save checkpoint
        #-----------------------------
        is_best = val_psnr > best_psnr
        
        if is_best:
            best_psnr = val_psnr
            logger.info(
            f"Best Model | Epoch : {epoch + 1} | "
            f"PSNR : {best_psnr:.2f} | "
            f"SSIM : {val_ssim:.4f} | "
            f"Acc  : {val_acc:.2f}%"
        )
        save_checkpoint({
                "epoch"      : epoch + 1,
                "model_name" : args.name,
                "base"       : args.base,
                "alpha"      : args.alpha,
                "model"      : model.state_dict(),
                "optimizer"  : optimizer.state_dict(),
                "best_psnr"  : best_psnr,
                "psnr"       : val_psnr,
                "ssim"       : val_ssim,
                "acc"        : val_acc,
                "loss"       : val_loss
                }, is_best, args.save_path)
    
    logger.info(f"Final PSNR: {best_psnr}")   

def train(train_loader, model, criterion_rec, criterion_cls, optimizer, device, logger, alpha):
    # Dropout, BatchNorm 등을 train mode로 설정
    model.train()
    
    total_loss = 0.0
    total_psnr = 0.0
    correct    = 0
    total      = 0
    
    for batch_idx, (images, clean_images, targets) in enumerate(train_loader):
        # data를 gpu로 이동
        images       = images.to(device, non_blocking=True)
        clean_images = clean_images.to(device, non_blocking=True)
        targets      = targets.to(device, non_blocking=True)

        # 이전 iteration의 gradient 제거
        optimizer.zero_grad()
        
        # Forward
        restored_images, weather_logits = model(images) #shape:
        
        restore_loss = criterion_rec(restored_images, clean_images)
        class_loss   = criterion_cls(weather_logits, targets)
        loss         = restore_loss + alpha * class_loss
        
        loss.backward()
        optimizer.step()
        
        with torch.no_grad():
            _, predicted = weather_logits.max(1)
        
            batch_size    = targets.size(0)
            batch_correct = predicted.eq(targets).sum().item()
            batch_psnr    = sum(psnr(restored_images, clean_images)) 
            
            total_loss += (loss.item() * batch_size)
            total_psnr += batch_psnr
            correct    += batch_correct
            total      += batch_size
        
        batch_psnr = batch_psnr / batch_size    
        batch_acc  = (100.0 * batch_correct / batch_size)
        
        
        logger.info(
            f"Train Batch [{batch_idx + 1}/{len(train_loader)}] | "
            f"Total Loss : {loss.item():.4f} | "
            f"Restore Loss : {restore_loss.item():.4f} | "
            f"Class Loss : {class_loss.item():.4f} | "
            f"PSNR : {batch_psnr:.2f} | "
            f"Acc : {batch_acc:.2f}"
            )
        
    average_loss = total_loss / total
    average_psnr = total_psnr / total
    accuracy     = 100.0 * correct / total
    
    return average_loss, average_psnr, accuracy

# ================================================================
# Validation
# ================================================================
def validate(val_loader, model, criterion_rec, criterion_cls, device, logger, alpha):
    # Dropout, BatchNorm 등을 eval mode로 설정
    model.eval()
    
    total_loss = 0.0
    total_psnr = 0.0
    total_ssim = 0.0
    correct    = 0
    total      = 0
    
    #validation에서는 gradient가 필요없음
    with torch.no_grad():
        for batch_idx, (images, clean_images, targets) in enumerate(val_loader):
            # data를 gpu로 이동
            images       = images.to(device, non_blocking=True)
            clean_images = clean_images.to(device, non_blocking=True)
            targets      = targets.to(device, non_blocking=True)
            
            # Forward
            restored_images, weather_logits = model(images)
            
            restore_loss = criterion_rec(restored_images, clean_images)
            class_loss   = criterion_cls(weather_logits, targets)
            loss         = restore_loss + alpha * class_loss 
            
            _, predicted = weather_logits.max(1)
            
            batch_size = targets.size(0)
            batch_correct = predicted.eq(targets).sum().item()
            batch_psnr    = sum(psnr(restored_images, clean_images))
            batch_ssim    = sum(ssim(restored_images, clean_images))
                        
            total_loss += loss.item() * batch_size
            total_psnr += batch_psnr
            total_ssim += batch_ssim
            total      += batch_size
            correct    += batch_correct
            
            batch_psnr = batch_psnr / batch_size
            batch_ssim = batch_ssim / batch_size
            batch_acc = (100.0 * batch_correct / batch_size)
            
            
            logger.info(
                f"Val Batch [{batch_idx+1}/{len(val_loader)}] | "
                f"Total Loss : {loss.item():.4f} | "
                f"Restore Loss : {restore_loss.item():.4f} | "
                f"Class Loss : {class_loss.item():.4f} | "
                f"PSNR : {batch_psnr:.2f} | "
                f"SSIM : {batch_ssim:.2f} | "
                f"Acc : {batch_acc:.2f}"
                    )
            
    average_loss = total_loss / total
    average_psnr = total_psnr / total
    average_ssim = total_ssim / total
    accuracy = (100.0 * correct / total)
        
    return average_loss, average_psnr, average_ssim, accuracy

# ================================================================
# Restore
# ================================================================
@torch.no_grad()
def restore(model, images, device):

    model.eval()

    images = images.to(device)

    restored_images, weather_logits = model(images)

    weather_labels = weather_logits.argmax(dim=1)

    return restored_images, weather_labels
if __name__ == "__main__":
    main()