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


from datetime import datetime



from PIL import Image

def load_model(checkpoint_path):

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=True)

    model = build_model(name=checkpoint["model_name"], base=checkpoint["base"], num_classes=checkpoint["num_classes"])

    model.load_state_dict(checkpoint["model"])
    model.to(device)
    model.eval()

    return model, device


@torch.no_grad()
def restore_img(image_path, model, device):
    
    transform = transforms.Compose([transforms.ToImage(), 
                                    transforms.ToDtype(torch.float32, scale=True)])
    
    with Image.open(image_path) as img:
        images = transform(img.convert("RGB")).unsqueeze(0)
    
    input_image = images.to(device)
    h, w = input_image.shape[-2:]
    input_image = torch.nn.functional.pad(input_image, (0, (-w) % 8, 0, (-h) % 8), mode="replicate")
    
    restored_image, m = model(input_image)
    restored_image = restored_image[:, :, :h, :w]
    
    weather_label = None
    
    if hasattr(model, "classification_head"):
        weather_logit = model.classification_head(m)
        weather_label = weather_logit.argmax(dim=1)
        
    return restored_image, weather_label



def main():
    from ai.utils import WeatherDataset, setup_logger, psnr, ssim
    from args.args_unet import main_args
    from ai.train.train_unet import validate
    from ai.utils.weather_report import WeatherReport, weather_names
    # 1. device
    parser = main_args()
    parser.add_argument("--checkpoint", type=str, required=True)
    parser.add_argument("--result_dir", type=str, default="./results")
    
    args = parser.parse_args()
    
    root = Path(__file__).resolve().parents[1]
    args.checkpoint = str(root / args.checkpoint)
    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
    
    names = weather_names(root / args.data_dir, checkpoint["num_classes"])
    if ("weather_names" in checkpoint) and (checkpoint["weather_names"] != names):
            raise ValueError("Checkpoint weather label order mismatch")
    
    run = checkpoint.get("run_id", "legacy")
    if not run.startswith("multihead_unet_") or not run.replace("_", "").isalnum():
        run = "legacy"
    
    test_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    
    #run_id를 해결해줘
    
    result_dir = root / args.result_dir / run / "test" / test_id
    result_dir.mkdir(parents=True, exist_ok=True)
    
    
    logger = setup_logger(str(result_dir))
    logger.info(args)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Device: {device}")
    
    
    print(checkpoint)
    # 2. dataset & dataloader
    data_dir =  root / args.data_dir
    orig_dir = root / args.orig_dir
    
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
    test_loss, test_psnr, test_ssim, test_acc = validate(test_loader, model, criterion_rec, criterion_cls, device, logger, checkpoint["alpha"], report=report)
    result = report.save(result_dir / "report", checkpoint=str(Path(args.checkpoint).resolve()),
                             model=checkpoint["model_name"], epoch=checkpoint["epoch"],
                             loss=test_loss, psnr=test_psnr, ssim=test_ssim, accuracy=test_acc)
    logger.info(f"PSNR {test_psnr:.2f} | SSIM {test_ssim:.4f} | Acc {test_acc:.2f}% | Macro F1 {result['macro_f1']:.4f}")
    logger.info(f"Results: {result_dir / 'report'}")

if __name__ == "__main__":
    main()