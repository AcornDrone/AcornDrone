import sys
import csv
import json
import yaml
from pathlib import Path

from ultralytics import YOLO

if not __package__ or __package__ in ("train", "test"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ai.args.args_yolo import main_args, parse_args
from ai.train.train_yolo import get_data_yaml
from ai.utils.logger import setup_logger, connect_ultralytics_log
from ai.utils.visualize import save_plot_png

    
def manage_path(args):
    # Start in root
    root = Path(__file__).resolve().parents[1]
    if args.colab:
        root = Path("/content/drive/MyDrive/TeamDetection")
        if not root.is_dir():
            raise FileNotFoundError(f"Please mount Google Drive: {root}")
    
    # Dataset
    data_yaml = get_data_yaml(root / args.data_dir)
    if args.dummy:
        data_yaml = root / args.dummy_dir / "total" / "data.yaml"
    
    # Weights
    run = args.run_name 
    checkpoint = root / args.save_path / run / "train" / "weights" / "yolo_best.pt"
    if args.pretrained:
        checkpoint = root / args.pretrained
    
    for path in (data_yaml, checkpoint):
        if not path.is_file():
            raise FileNotFoundError(f"Check Path: {path}")
    
    # Results
    data_name = data_yaml.parent.name
    if data_name == "restored":
        data_name = f"restored_{data_yaml.parents[2].name}"
    
    test_dir = root / args.save_path / run / args.split / data_name
    test_dir.mkdir(parents=True, exist_ok=True)
    
    return data_yaml, test_dir, checkpoint


def main(parse=parse_args):
    #==================================
    # 1. Arguments & Device
    #==================================
    parser = main_args("test")
    args = parse(parser)
    
    data_yaml, test_dir, checkpoint = manage_path(args)
    device = args.device
    
    #==================================
    # 2. Directory & Logger
    #==================================
    logger = setup_logger(str(test_dir), "test.log")
    logger.info(args)
    logger.info(f"Device: {device if device is not None else 'auto'}")
    logger.info(f"Data YAML: {data_yaml} | Split: {args.split}")

    #==================================
    # 3. Dataset & DataLoader
    #==================================
    # Ultralytics 내부에서 처리
    
    #==================================
    # 4. Model
    #==================================
    model = YOLO(str(checkpoint))
    connect_ultralytics_log(logger)
    model.add_callback("on_plot_figure", save_plot_png)
    
    #==================================
    # 5. Test
    #==================================
    metrics = validate(model, args, data_yaml, test_dir, device)
    
    #==================================
    # 6. Save Results
    #==================================
    report = {
        "checkpoint": str(checkpoint), "data": str(data_yaml),
        "split": args.split, "imgsz": args.imgsz, "batch_size": args.batch_size,
        "conf": args.conf, "iou": args.iou,
        "precision": float(metrics.box.mp), "recall": float(metrics.box.mr),
        "map50": float(metrics.box.map50), "map50_95": float(metrics.box.map),
        "speed_ms_per_image": {k: float(v) for k, v in metrics.speed.items()},
    }
    with (test_dir / "metrics.json").open("w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=4)
    logger.info(f"mAP50 {report['map50']:.4f} | mAP50-95 {report['map50_95']:.4f}")
    save_by_weather(model, args, data_yaml, test_dir, device, logger)
    save_detect(model, args, data_yaml, test_dir, device, logger)
    logger.info(f"Results: {test_dir}")
    return report


def validate(model, args, data_yaml, result_dir, device):
    return model.val(
        data=str(data_yaml), split=args.split,
        project=str(result_dir.parent), name=result_dir.name,
        batch=args.batch_size, imgsz=args.imgsz, workers=args.workers,
        device=device, conf=args.conf, iou=args.iou,
        plots=True, exist_ok=True,
    )

def save_by_weather(model, args, data_yaml, test_dir, device, logger):
    with open(data_yaml, encoding="utf-8") as f:
        config = yaml.safe_load(f)
    if "weather_names" not in config:
        return
    weather_dir = test_dir / "by_weather"
    weather_dir.mkdir(exist_ok=True)
    
    rows=[]
    for folder in config[args.split]:
        weather = Path(folder).parent.name
        
        weather_yaml = weather_dir / f"{weather}.yaml"
        config_one = {"path": str(data_yaml.parent), 
                      "train": folder, "val": folder, "test": folder, 
                      "nc": config["nc"], "names": config["names"]}
        with open(weather_yaml, "w", encoding="utf-8") as f:
            yaml.safe_dump(config_one, f, allow_unicode=True, sort_keys=False)
        
        weather_metrics = validate(model, args, weather_yaml, weather_dir / weather, device)
        rows.append({
            "weather": weather,
            "map50": float(weather_metrics.box.map50),
            "map50_95": float(weather_metrics.box.map),
            "precision": float(weather_metrics.box.mp),
            "recall": float(weather_metrics.box.mr),})
        logger.info(f"{weather} | mAP50 {rows[-1]['map50']:.4f} | mAP50-95 {rows[-1]['map50_95']:.4f}")
    
    with open(test_dir / "by_weather.csv", "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

def save_detect(model, args, data_yaml, test_dir, device, logger):
    """예측한 박스를 그린 사진을 폴더(날씨)별로 저장한다."""
    with open(data_yaml, encoding="utf-8") as f:
        config = yaml.safe_load(f)
    folders = config[args.split]
    if isinstance(folders, str):        # KIIT-MiTA는 폴더가 1개라 글자로 적혀 있음
        folders = [folders]
    
    for folder in folders:
        save_dir = test_dir / "detect" / Path(folder).parent.name
        save_dir.mkdir(parents=True, exist_ok=True)
        
        # conf: mAP 계산은 0.001(args.conf), 사람이 보는 사진은 0.25
        results = model.predict(
            source=str(data_yaml.parent / folder), stream=True, verbose=False,
            conf=0.25, iou=args.iou, imgsz=args.imgsz, device=device,
        )
        for result in results:
            result.save(str(save_dir / f"{Path(result.path).stem}.jpg"))
        logger.info(f"Detect images: {save_dir}")

if __name__ == "__main__":
    main()
