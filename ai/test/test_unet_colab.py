import sys
from pathlib import Path
import json

import torch
import torch.nn as nn

from torch.utils.data import DataLoader
from torchvision.transforms import v2 as transforms

# from torchvision import transforms

if not __package__ or __package__ in ("train", "test"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ai.models.unet import build_model
from ai.utils import WeatherDataset, setup_logger, psnr, ssim
from ai.args.args_unet import main_args
from ai.train.train_unet_colab import parse_colab_args, validate
from ai.utils.weather_report import WeatherReport, weather_names
from datetime import datetime

def main():
    # 1. device
    parser = main_args()
    parser.add_argument("--checkpoint", type=str, required=True)
    parser.add_argument("--result_dir", type=str, default="./results")

    args = parse_colab_args(parser)

    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=True)

    names = weather_names( Path(args.data_dir), checkpoint["num_classes"])
    if ("weather_names" in checkpoint) and (checkpoint["weather_names"] != names):
            raise ValueError("Checkpoint weather label order mismatch")

    run = checkpoint.get("run_id", "legacy")
    if not run.startswith("multihead_unet_") or not run.replace("_", "").isalnum():
        run = "legacy"

    test_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")


    result_dir = Path(args.result_dir) / run / "test" / test_id
    result_dir.mkdir(parents=True, exist_ok=True)
    # 복원 이미지 저장 경로
    restore_dir = result_dir / "restore_imgs"
    # restore_dir = Path("/content/drive/MyDrive/TeamDetection/results/resotre_img") / run / test_id
    restore_dir.mkdir(parents=True, exist_ok=True)
    logger = setup_logger(str(result_dir))
    logger.info(args)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Device: {device}")


    # 2. dataset & dataloader
    data_dir =  Path(args.data_dir)
    orig_dir = Path(args.orig_dir)

    test_transform   = transforms.Compose([transforms.ToImage(),transforms.ToDtype(torch.float32, scale=True)])
    test_dataset  = WeatherDataset(root=data_dir, orig = orig_dir, split="test",  transform=test_transform)
    test_loader  = DataLoader(test_dataset,  batch_size=1, shuffle=False, num_workers = args.workers, pin_memory=False)

    # 3. model
    model = build_model(name=checkpoint["model_name"], base=checkpoint["base"], num_classes=checkpoint["num_classes"])
    model.load_state_dict(checkpoint["model"], strict=True)
    model.to(device)
    model.eval()

    logger.info(model)
    logger.info(f"Model: {checkpoint['model_name']}")
    logger.info(f"Epoch: {checkpoint['epoch']}")

    criterion_rec = nn.L1Loss()
    criterion_cls = nn.CrossEntropyLoss()

    report = WeatherReport(names)
    test_loss, test_psnr, test_ssim, test_acc = validate(test_loader, model, criterion_rec, criterion_cls, device, logger, checkpoint["alpha"], report=report, restore_dir=restore_dir)
    result = report.save(result_dir / "report", checkpoint=str(Path(args.checkpoint).resolve()),
                             model=checkpoint["model_name"], epoch=checkpoint["epoch"],
                             loss=test_loss, psnr=test_psnr, ssim=test_ssim, accuracy=test_acc)
    
    logger.info(f"PSNR {test_psnr:.2f} | SSIM {test_ssim:.4f} | Acc {test_acc:.2f}% | Macro F1 {result['macro_f1']:.4f}")
    logger.info(f"Results: {result_dir / 'report'}")

if __name__ == "__main__":
    main()
