import sys
import shutil
import yaml
from pathlib import Path

import torch
import torch.nn as nn

from torch.utils.data import DataLoader
from torchvision.transforms import v2 as transforms
# from torchvision import transforms

if not __package__ or __package__ in ("train", "test"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ai.models.unet import build_model
from datetime import datetime
from ai.utils import WeatherDataset, setup_logger, psnr, ssim
from ai.args.args_unet import main_args
from ai.train.train_unet import validate
from ai.utils.weather_report import WeatherReport, weather_names
from PIL import Image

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
    run = args.run_name
    checkpoint_dir = root / args.save_path / run / "train" / "weights" / "unet_best.pth"
    
    if args.pretrained:
        checkpoint_dir = root / args.pretrained

    for path in (data_dir, orig_dir, checkpoint_dir):
        if not path.exists():
            raise FileNotFoundError(f"경로를 확인하세요: {path}")

    # Results
    test_dir = root / args.save_path / run / "test"
    restore_dir = test_dir / "restored"
    restore_dir.mkdir(parents=True, exist_ok=True)
    
    return data_dir, orig_dir, test_dir, restore_dir, checkpoint_dir

def save_yolo_data(data_dir, restore_dir, names):
    for weather in names:
        shutil.copytree(data_dir / "test" / weather / "labels",
                        restore_dir / "test" / weather / "labels",
                        dirs_exist_ok=True)
    with open(data_dir / "data.yaml", encoding='utf-8') as f:
        config = yaml.safe_load(f)
    config["train"] = list(config["test"])
    config["val"] = list(config["test"])
    
    with open(restore_dir / "data.yaml", "w", encoding='utf-8') as f:
        yaml.safe_dump(config, f, allow_unicode=True, sort_keys=False)


def main():
    #----------------------------
    # 1. Device
    #----------------------------
    parser = main_args()
    args = parser.parse_args()
    
    data_dir, orig_dir, test_dir, restore_dir, checkpoint_dir = manage_path(args)
    
    logger = setup_logger(str(test_dir), "test.log")
    logger.info(f"Checkpoints: {checkpoint_dir} | Results: {test_dir}")
    logger.info(args)
    
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Device: {device}")
    
    # test_id = datetime.now().strftime(f"{args.model}%Y%m%d_%H%M")
    checkpoint = torch.load(checkpoint_dir, map_location="cpu", weights_only=True)

    #-----------------------------
    # 2. Data Processing & Loader
    #-----------------------------
    test_transform   = transforms.Compose([transforms.ToImage(),
                                           transforms.ToDtype(torch.float32, scale=True)])
    test_dataset  = WeatherDataset(root=data_dir, orig = orig_dir, split="test",  transform=test_transform)
    test_loader  = DataLoader(test_dataset,  batch_size=1, shuffle=False, num_workers = args.workers, pin_memory=False)
    
    names = weather_names(data_dir, args.num_classes)
    if ("weather_names" in checkpoint) and (checkpoint["weather_names"] != names):
        raise ValueError("Checkpoint weather label order mismatch")
    
    #-----------------------------
    # 3. Load Model
    #-----------------------------
    model = build_model(name=checkpoint["model_name"], base=checkpoint["base"], num_classes=checkpoint["num_classes"])
    model.load_state_dict(checkpoint["model"], strict=True)
    model.to(device)
    model.eval()
    
    logger.info(model)
    logger.info(f"Model: {checkpoint['model_name']} | Epoch: {checkpoint['epoch']}")
    
    #-----------------------------
    # 4. Criterion / Optimizer
    #-----------------------------
    criterion_rec = nn.L1Loss()
    criterion_cls = nn.CrossEntropyLoss()
    
    #-----------------------------
    # 5. Test
    #-----------------------------
    report = WeatherReport(names)
    test_loss, test_psnr, test_ssim, test_acc = validate(test_loader, model, criterion_rec, criterion_cls, device, logger, checkpoint["alpha"], report=report, restore_dir=restore_dir)
    save_yolo_data(data_dir, restore_dir, names)
    logger.info(f"Results: {test_dir}")
    
    
    # 복원 전 점수
    before = {name: [] for name in names}
    for images, clean_images, targets in test_loader:
        name = names[targets.item()]
        before[name].append((psnr(images, clean_images)[0], ssim(images, clean_images)[0]))

    for name, values in before.items():
        p, s = zip(*values)
        logger.info(f"복원 전 {name} | PSNR {sum(p)/len(p):.2f} | SSIM {sum(s)/len(s):.4f}")
        
        
    #-----------------------------
    # 6. Save results
    #-----------------------------
    result = report.save(test_dir, checkpoint=str(checkpoint_dir),
                        model=checkpoint["model_name"], epoch=checkpoint["epoch"],
                        loss=test_loss, psnr=test_psnr, ssim=test_ssim, accuracy=test_acc)
    logger.info(f"PSNR {test_psnr:.2f} | SSIM {test_ssim:.4f} | Acc {test_acc:.2f}% | Macro F1 {result['macro_f1']:.4f}")
    
# Use in backend/service/ai_service.py
def load_model(checkpoint_path):

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)
    
    model = build_model(name=checkpoint["model_name"], base=checkpoint["base"], num_classes=checkpoint["num_classes"])
    
    model.load_state_dict(checkpoint["model"])
    model.to(device)
    model.eval()
    
    return model, device

# Use in backend/service/ai_service.py
@torch.no_grad()
def restore_img(image_path, model, device):
    transform = transforms.Compose([transforms.ToImage(), 
                                    transforms.ToDtype(torch.float32, scale=True)])
    
    with Image.open(image_path) as img:
        images = transform(img.convert("RGB")).unsqueeze(0)
    
    input_image = images.to(device)
    h, w = input_image.shape[-2:]

    input_image = torch.nn.functional.pad(input_image, (0, (-w) % 16, 0, (-h) % 16), mode="replicate")
    
    restored_image, m = model(input_image)
    restored_image = restored_image[:, :, :h, :w]
    
    weather_label = None
    
    if hasattr(model, "classification_head"):
        weather_logit = model.classification_head(m)
        weather_label = weather_logit.argmax(dim=1)
        
    return restored_image, weather_label


if __name__ == "__main__":
    main()