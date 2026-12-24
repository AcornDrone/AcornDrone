import json
import sys
from datetime import datetime
from pathlib import Path

if not __package__ or __package__ in ("train", "test"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ai.args.args_yolo import main_args, parse_args
from ai.train.train_yolo import get_data_yaml


def main(parse=parse_args):
    # 1. Arguments & Device
    parser = main_args("test")
    args = parse(parser)
    root = Path(__file__).resolve().parents[1]
    device = args.device
    checkpoint = root / args.checkpoint
    if not checkpoint.is_file():
        raise FileNotFoundError(checkpoint)

    # 2. Directory & Logger
    run = args.run_name or datetime.now().strftime("yolo_%Y%m%d_%H%M%S_%f")
    test_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    result_dir = root / args.result_dir / run / args.split / test_id

    # 3. Dataset & DataLoader
    data_dir = root / args.data_dir
    data_yaml = get_data_yaml(data_dir)
    if not data_yaml.is_file():
        raise FileNotFoundError(data_yaml)

    from ai.utils.logger import setup_logger, connect_ultralytics_log
    from ultralytics import YOLO

    result_dir.mkdir(parents=True, exist_ok=False)
    logger = setup_logger(str(result_dir))
    logger.info(args)
    logger.info(f"Device: {device if device is not None else 'auto'}")
    logger.info(f"Data YAML: {data_yaml} | Split: {args.split}")

    # 4. Model
    model = YOLO(str(checkpoint))
    connect_ultralytics_log(logger)
    # 5. Validation & Report
    metrics = validate(model, args, data_yaml, result_dir, device)
    report = {
        "checkpoint": str(checkpoint), "data": str(data_yaml),
        "split": args.split, "imgsz": args.imgsz, "batch_size": args.batch_size,
        "conf": args.conf, "iou": args.iou,
        "precision": float(metrics.box.mp), "recall": float(metrics.box.mr),
        "map50": float(metrics.box.map50), "map50_95": float(metrics.box.map),
        "speed_ms_per_image": {k: float(v) for k, v in metrics.speed.items()},
    }
    with (result_dir / "metrics.json").open("w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=4)
    logger.info(f"mAP50 {report['map50']:.4f} | mAP50-95 {report['map50_95']:.4f}")
    logger.info(f"Results: {result_dir}")
    return report


def validate(model, args, data_yaml, result_dir, device):
    return model.val(
        data=str(data_yaml), split=args.split,
        project=str(result_dir.parent), name=result_dir.name,
        batch=args.batch_size, imgsz=args.imgsz, workers=args.workers,
        device=device, conf=args.conf, iou=args.iou,
        plots=True, exist_ok=True,
    )


if __name__ == "__main__":
    main()
