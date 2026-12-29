import sys
import json
import time
from pathlib import Path

import torch
from PIL import Image, ImageDraw, ImageFont
from torchvision.transforms.functional import to_tensor, to_pil_image

if not __package__ or __package__ in ("train", "test"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ai.args.args_pipeline import main_args
from ai.models.pipeline import load_pipeline
from ai.utils.logger import setup_logger

# python ai/test/test_pipeline.py --run_name serial_1
# python ai/test/test_pipeline.py --run_name parallel_1 --mode parallel


def manage_path(args):
    # Start in root
    root = Path(__file__).resolve().parents[1]
    if args.colab:
        root = Path("/content/drive/MyDrive/TeamDetection")
        if not root.is_dir():
            raise FileNotFoundError(f"Please mount Google Drive: {root}")

    # Input
    input_path = root / args.data_dir

    # Weights
    unet_path = root / "results/unet" / args.unet / "train/weights/unet_best.pth"
    yolo_path = root / "results/yolo" / args.yolo / "train/weights/yolo_best.pth"

    for path in (input_path, unet_path):
        if not path.exists():
            raise FileNotFoundError(f"Check Path: {path}")
    if not yolo_path.is_file():
        raise FileNotFoundError(f"먼저 실행하세요: python ai/utils/convert_yolo.py --run_name {args.yolo}")

    # Results
    test_dir = root / args.save_path / args.run_name / "test"
    for folder in ("restored", "detect"):
        (test_dir / folder).mkdir(parents=True, exist_ok=True)

    return input_path, unet_path, yolo_path, test_dir


def find_images(input_path):
    if input_path.is_file():
        return [input_path]
    return sorted(p for p in input_path.rglob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png"))


def draw_boxes(image, boxes):
    """사진 위에 박스와 "클래스 점수"를 그린다. 글씨와 선은 사진 크기에 맞춘다."""
    drawn = image.copy()
    draw = ImageDraw.Draw(drawn)
    size = max(14, max(image.size) // 45)
    font = ImageFont.load_default(size)

    for box in boxes:
        x1, y1, x2, y2 = box["bbox"]
        text = f"{box['class']} {box['confidence']:.2f}"
        y = max(y1 - size * 1.3, 0)
        draw.rectangle((x1, y1, x2, y2), outline="red", width=max(2, size // 8))
        draw.rectangle(draw.textbbox((x1, y), text, font=font), fill="red")
        draw.text((x1, y), text, font=font, fill="white")
    return drawn


def main():
    #==================================
    # 1. Arguments & Device
    #==================================
    args = main_args().parse_args()
    input_path, unet_path, yolo_path, test_dir = manage_path(args)
    device = torch.device(args.device or ("cuda" if torch.cuda.is_available() else "cpu"))

    #==================================
    # 2. Directory & Logger
    #==================================
    logger = setup_logger(str(test_dir), "test.log")
    logger.info(args)
    logger.info(f"Device: {device} | Mode: {args.mode}")
    logger.info(f"U-Net: {unet_path}")
    logger.info(f"YOLO: {yolo_path}")

    #==================================
    # 3. Images
    #==================================
    image_paths = find_images(input_path)
    if not image_paths:
        raise FileNotFoundError(f"No images: {input_path}")
    logger.info(f"Images: {len(image_paths)}")

    #==================================
    # 4. Model
    #==================================
    pipeline = load_pipeline(unet_path, yolo_path, device, args.mode)

    #==================================
    # 5. Test
    #==================================
    results = []
    for number, image_path in enumerate(image_paths, start=1):
        with Image.open(image_path) as img:
            image = to_tensor(img.convert("RGB")).unsqueeze(0).to(device)

        start = time.perf_counter()
        output = pipeline.predict(image, args.imgsz, args.conf, args.iou)
        ms = (time.perf_counter() - start) * 1000

        name = f"{image_path.stem}.jpg"
        restored = to_pil_image(output["restored"][0].cpu())
        restored.save(test_dir / "restored" / name, quality=95)
        draw_boxes(restored, output["boxes"]).save(test_dir / "detect" / name, quality=95)

        results.append({"image": name, "weather": output["weather"], "ms": round(ms, 1), "boxes": output["boxes"]})
        logger.info(f"[{number}/{len(image_paths)}] {name} | {output['weather']} | boxes {len(output['boxes'])} | {ms:.0f}ms")

    #==================================
    # 6. Save Results
    #==================================
    with open(test_dir / "result.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=4)
    logger.info(f"Results: {test_dir}")


if __name__ == "__main__":
    main()
