import sys
from datetime import datetime
from pathlib import Path

if not __package__ or __package__ in ("train", "test"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ai.args.args_yolo import main_args, parse_args
from ultralytics.models.yolo.detect import DetectionTrainer
from ai.utils import OriginalDataset, WeatherDetectDataset

# python ai/train/train_yolo.py --run_name yolo_original --data_dir dataset/KIIT-MiTA/KIIT-MiTA.yml
# python ai/train/train_yolo.py --run_name yolo_weather --data_dir dataset/total


def get_data_yaml(data_dir):
    """폴더와 YAML 파일 경로를 모두 허용한다."""
    if data_dir.suffix.lower() in (".yaml", ".yml"):
        return data_dir
    return data_dir / "data.yaml"


def main(parse=parse_args):
    # 1. Arguments & Device
    parser = main_args()
    args = parse(parser)
    root = Path(__file__).resolve().parents[1]
    device = args.device  # None이면 Ultralytics가 자동 선택

    # 2. Directory & Logger
    run = args.run_name or datetime.now().strftime("yolo_%Y%m%d_%H%M%S_%f")
    checkpoint_dir = root / args.save_path
    resume = root / args.resume if args.resume else None
    if resume and not resume.is_file():
        raise FileNotFoundError(resume)

    # 3. Dataset & DataLoader
    # YOLO는 YAML의 train, val 항목으로 내부 DataLoader를 생성한다.
    # 재개 시 별도 경로를 주지 않으면 체크포인트 설정을 유지한다.
    data_yaml = None
    if args.data_dir is not None:
        data_dir = root / args.data_dir
        data_yaml = get_data_yaml(data_dir)
        if not data_yaml.is_file():
            raise FileNotFoundError(data_yaml)

    from ai.utils.logger import setup_logger, connect_ultralytics_log
    from ultralytics import YOLO

    logger = setup_logger(str(root / args.result_dir / run))
    logger.info(args)
    logger.info(f"Device: {device if device is not None else 'auto'}")
    logger.info(f"Data YAML: {data_yaml or 'resume checkpoint'}")

    # 4. Model
    weights = root / args.pretrained if args.pretrained else "yolo26n.pt"
    model = YOLO(str(resume or weights))
    connect_ultralytics_log(logger)
    def log_epoch(trainer):
        values = {**trainer.label_loss_items(trainer.tloss), **trainer.metrics}
        text = " | ".join(f"{k}: {v:.4f}" for k, v in values.items())
        logger.info(f"Epoch [{trainer.epoch + 1}/{trainer.epochs}] {text}")

    model.add_callback("on_model_save", log_epoch)

    # Ultralytics 기본 이름(last.pt, best.pt)을 학습 시작 직전에 바꾼다.
    def rename_weights(trainer):
        trainer.last = trainer.wdir / "yolo_check.pt"
        trainer.best = trainer.wdir / "yolo_best.pt"

    model.add_callback("on_pretrain_routine_start", rename_weights)
    # 5. Train
    metrics = train(model, args, data_yaml, checkpoint_dir, run, device)
    logger.info(f"Training results: {model.trainer.save_dir}")
    return metrics

def build_trainer(data_yaml):
    root = data_yaml.parent
    dataset_class = {"KIIT-MiTA": OriginalDataset, "total": WeatherDetectDataset}.get(root.name)
    if dataset_class is None:       # restored 등 다른 데이터는 YAML 기본 방식
        return DetectionTrainer

    class Trainer(DetectionTrainer):
        def build_dataset(self, img_path, mode="train", batch=None):
            is_train = mode == "train"
            return dataset_class(
                root, split="train" if is_train else "valid",
                imgsz=self.args.imgsz, batch_size=batch, hyp=self.args,
                augment=is_train, rect=not is_train, pad=0.0 if is_train else 0.5,
                stride=max(int(self.model.stride.max()), 32),
                cache=self.args.cache or None, prefix=f"{mode}: ",
            )

    return Trainer

def train(model, args, data_yaml, checkpoint_dir, run, device):
    if args.resume:
        options = {"resume": True}
        if device is not None:
            options["device"] = device
        if data_yaml is not None:
            options["data"] = str(data_yaml)
        return model.train(**options)

    optimizer = {} if args.lr is None else {"optimizer": "AdamW", "lr0": args.lr}
    return model.train(
        trainer=build_trainer(data_yaml),
        data=str(data_yaml),
        project=str(checkpoint_dir), name=run,
        epochs=args.epochs, batch=args.batch_size, imgsz=args.imgsz,
        workers=args.workers, seed=args.seed, device=device,
        save=True, exist_ok=False, **optimizer,
    )


if __name__ == "__main__":
    main()
