import copy
import math
import random
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision.ops import box_iou
from torchvision.transforms import v2 as transforms

if not __package__ or __package__ in ("train", "test"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from args.args_yolo import main_args, parse_args
from ai.models.yolo import YOLOLoss, build_yolo, postprocess
from ai.utils.dataset_yolo import DetectionDataset, collate_fn
from ai.utils.logger import setup_logger

# python ai/train/custom_train_yolo.py --run_name custom_original --data_dir dataset/KIIT-MiTA
# python ai/train/custom_train_yolo.py --run_name custom_weather --data_dir dataset/total


def main():
    #-----------------------------
    # 1. Arguments & Device
    #-----------------------------
    parser = main_args()
    parser.add_argument("--scale", choices=["n", "s"], default="n", help="모델 크기")
    args = parse_args(parser)

    root = Path(__file__).resolve().parents[1]
    device = torch.device(args.device or ("cuda" if torch.cuda.is_available() else "cpu"))

    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)

    #-----------------------------
    # 2. Directory & Logger
    #-----------------------------
    resume = root / args.resume if args.resume else None
    run = resume.parent.name if resume else args.run_name or datetime.now().strftime("custom_yolo_%Y%m%d_%H%M%S")
    checkpoint_dir = root / args.save_path / run
    checkpoint_dir.mkdir(parents=True, exist_ok=resume is not None)     # 같은 이름의 실험은 덮어쓰지 않음

    logger = setup_logger(str(root / args.result_dir / run))
    logger.info(args)
    logger.info(f"Device: {device} | Checkpoints: {checkpoint_dir}")

    #-----------------------------
    # 3. Data Processing
    #-----------------------------
    checkpoint = torch.load(resume, map_location=device, weights_only=True) if resume else None
    data_dir = Path(checkpoint["data_dir"]) if resume and args.data_dir is None else root / args.data_dir

    train_transform = transforms.Compose([transforms.ToImage(),
                                          transforms.Resize(None, max_size=args.imgsz),
                                          transforms.ColorJitter(brightness=0.4, saturation=0.7, hue=0.015),
                                          transforms.RandomHorizontalFlip(),
                                          transforms.RandomAffine(0, translate=(0.1, 0.1), scale=(0.5, 1.5), fill=114),
                                          transforms.SanitizeBoundingBoxes(min_size=2),
                                          transforms.ToDtype(torch.float32, scale=True)])
    val_transform   = transforms.Compose([transforms.ToImage(),
                                          transforms.Resize(None, max_size=args.imgsz),
                                          transforms.ToDtype(torch.float32, scale=True)])

    train_dataset = DetectionDataset(data_dir, split="train", transform=train_transform)
    val_dataset   = DetectionDataset(data_dir, split="valid", transform=val_transform)
    names = train_dataset.names
    logger.info(f"Train: {len(train_dataset)} | Val: {len(val_dataset)} | Names: {names}")

    #-----------------------------
    # 4. Data Loader
    #-----------------------------
    train_loader = DataLoader(train_dataset, batch_size=args.batch_size, shuffle=True,  num_workers=args.workers, collate_fn=collate_fn)
    val_loader   = DataLoader(val_dataset,   batch_size=args.batch_size, shuffle=False, num_workers=args.workers, collate_fn=collate_fn)

    #-----------------------------
    # 5. Load Model
    #-----------------------------
    if resume:
        args.scale, args.epochs = checkpoint["scale"], checkpoint["epochs"]
        weights = None
    else:
        weights = root / args.pretrained if args.pretrained else f"yolo26{args.scale}.pt"
    model = build_yolo(len(names), args.scale, weights).to(device)
    ema = EMA(model)

    images, targets, _ = next(iter(val_loader))
    outputs = ema.model(images.to(device))
    logger.info(f"Images: {tuple(images.shape)} | Targets: {tuple(targets.shape)}")
    logger.info(f"Outputs: { {name: tuple(value.shape) for name, value in outputs.items()} }")
    logger.info(f"Params: {sum(p.numel() for p in model.parameters()):,}")

    #-----------------------------
    # 6. Criterion / Optimizer
    #-----------------------------
    criterion = YOLOLoss()
    optimizer = build_optimizer(model, args.lr or 0.01 / (4 + len(names)))
    scheduler = build_scheduler(optimizer, args.epochs, len(train_loader))
    scaler = torch.amp.GradScaler(device.type, enabled=device.type == "cuda")
    accumulate = max(round(64 / args.batch_size), 1)        # 이미지 64장마다 한 번 update

    start_epoch, best_map = 0, -1.0
    if resume:
        model.load_state_dict(checkpoint["model"])
        ema.model.load_state_dict(checkpoint["ema"])
        ema.updates = checkpoint["ema_updates"]
        optimizer.load_state_dict(checkpoint["optimizer"])
        scheduler.load_state_dict(checkpoint["scheduler"])
        scaler.load_state_dict(checkpoint["scaler"])
        start_epoch, best_map = checkpoint["epoch"], checkpoint["best_map"]
        logger.info(f"Resume epoch: {start_epoch} | Best mAP50-95: {best_map:.4f}")

    #-----------------------------
    # 7. Training / Validation
    #-----------------------------
    for epoch in range(start_epoch, args.epochs):
        logger.info(f"Epoch[{epoch+1}/{args.epochs}]")

        train_loss = train(train_loader, model, criterion, optimizer, scheduler, scaler, ema, accumulate, device, logger)
        val_loss, metrics = validate(val_loader, ema.model, criterion, device)

        logger.info(f"Train Loss : {format_loss(train_loss)}")
        logger.info(f"Val Loss : {format_loss(val_loss)} | mAP50 : {metrics['map50']:.4f} | mAP50-95 : {metrics['map50_95']:.4f}")

        #-----------------------------
        # 8. Save checkpoint
        #-----------------------------
        is_best = metrics["map50_95"] > best_map
        best_map = max(best_map, metrics["map50_95"])
        state = {
            "epoch"      : epoch + 1,
            "epochs"     : args.epochs,
            "scale"      : args.scale,
            "names"      : names,
            "data_dir"   : str(data_dir),
            "model"      : model.state_dict(),
            "ema"        : ema.model.state_dict(),      # 평가와 추론에는 이 가중치를 사용
            "ema_updates": ema.updates,
            "optimizer"  : optimizer.state_dict(),
            "scheduler"  : scheduler.state_dict(),
            "scaler"     : scaler.state_dict(),
            "best_map"   : best_map,
        }
        torch.save(state, checkpoint_dir / "last.pt")
        if is_best:
            torch.save(state, checkpoint_dir / "best.pt")
            logger.info(f"Best Model | Epoch : {epoch+1} | mAP50-95 : {best_map:.4f}")

    #-----------------------------
    # 9. Test (best.pt)
    #-----------------------------
    test_dataset = DetectionDataset(data_dir, split="test", transform=val_transform)
    test_loader  = DataLoader(test_dataset, batch_size=args.batch_size, shuffle=False, num_workers=args.workers, collate_fn=collate_fn)

    ema.model.load_state_dict(torch.load(checkpoint_dir / "best.pt", map_location=device, weights_only=True)["ema"])
    _, metrics = validate(test_loader, ema.model, criterion, device)
    logger.info(f"Test | mAP50 : {metrics['map50']:.4f} | mAP50-95 : {metrics['map50_95']:.4f}")
    for label, ap in metrics["ap"].items():
        logger.info(f"  {names[label]:<20} AP50 : {ap[0]:.4f} | AP50-95 : {ap.mean():.4f}")


# ================================================================
# Optimizer / Scheduler / EMA
# ================================================================
def build_optimizer(model, lr, weight_decay=5e-4):
    # bias와 BatchNorm(1차원)에는 weight decay를 적용하지 않음
    decay    = [p for p in model.parameters() if p.ndim > 1]
    no_decay = [p for p in model.parameters() if p.ndim <= 1]
    return torch.optim.AdamW([{"params": decay, "weight_decay": weight_decay},
                              {"params": no_decay, "weight_decay": 0.0}], lr=lr)


def build_scheduler(optimizer, epochs, num_batches):
    """처음 3 epoch은 lr을 0에서 올리고, 이후 1%까지 선형으로 낮춘다. batch마다 호출한다."""
    warmup = min(3, epochs - 1) * num_batches

    def ratio(step):
        decay = 1 - 0.99 * step / (epochs * num_batches)
        return decay * min(1.0, step / warmup) if warmup else decay

    return torch.optim.lr_scheduler.LambdaLR(optimizer, ratio)


class EMA:
    """학습 중인 가중치의 이동 평균. 검증과 저장에 사용한다."""
    def __init__(self, model):
        self.model = copy.deepcopy(model).eval().requires_grad_(False)
        self.updates = 0

    @torch.no_grad()
    def update(self, model):
        self.updates += 1
        decay = 0.9999 * (1 - math.exp(-self.updates / 2000))
        for average, value in zip(self.model.state_dict().values(), model.state_dict().values()):
            if average.is_floating_point():
                average.lerp_(value, 1 - decay)


# ================================================================
# Train
# ================================================================
def train(train_loader, model, criterion, optimizer, scheduler, scaler, ema, accumulate, device, logger):
    model.train()
    total_loss = {}
    optimizer.zero_grad()

    for batch_idx, (images, targets, _) in enumerate(train_loader):
        # data를 gpu로 이동
        images  = images.to(device, non_blocking=True)
        targets = targets.to(device, non_blocking=True)

        # Forward
        with torch.autocast(device.type, enabled=scaler.is_enabled()):
            outputs = model(images)
        loss, loss_items = criterion(outputs, targets, images.shape[-2:])
        if not torch.isfinite(loss):
            raise FloatingPointError(f"loss가 발산했습니다: {loss_items}")

        # Backward: gradient를 여러 batch 동안 누적
        scaler.scale(loss / accumulate).backward()

        # Update
        if (batch_idx + 1) % accumulate == 0 or batch_idx + 1 == len(train_loader):
            scaler.unscale_(optimizer)
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=10.0)
            scaler.step(optimizer)
            scaler.update()
            optimizer.zero_grad()
            ema.update(model)
        scheduler.step()

        for name, value in loss_items.items():
            total_loss[name] = total_loss.get(name, 0.0) + value / len(train_loader)

        if (batch_idx + 1) % 20 == 0 or batch_idx + 1 == len(train_loader):
            logger.info(f"Train Batch [{batch_idx+1}/{len(train_loader)}] | {format_loss(loss_items)} | "
                        f"Objects : {len(targets)} | LR : {scheduler.get_last_lr()[0]:.6f}")

    return total_loss


# ================================================================
# Validation
# ================================================================
@torch.no_grad()
def validate(val_loader, model, criterion, device):
    model.eval()
    total_loss = {}
    detections, ground_truths = [], []

    for images, targets, _ in val_loader:
        images  = images.to(device, non_blocking=True)
        targets = targets.to(device, non_blocking=True)

        outputs = model(images)
        _, loss_items = criterion(outputs, targets, images.shape[-2:])
        for name, value in loss_items.items():
            total_loss[name] = total_loss.get(name, 0.0) + value / len(val_loader)

        for i, detection in enumerate(postprocess(outputs, conf=0.001)):
            detections.append(detection.cpu())
            ground_truths.append(targets[targets[:, 0] == i, 1:].cpu())

    return total_loss, mean_average_precision(detections, ground_truths)


# ================================================================
# Metric
# ================================================================
def mean_average_precision(detections, ground_truths):
    """
    detections    : 이미지마다 (N, 6) = x1, y1, x2, y2, score, class (score 내림차순)
    ground_truths : 이미지마다 (M, 5) = class, x1, y1, x2, y2
    """
    thresholds = np.linspace(0.5, 0.95, 10)
    correct = np.concatenate([match(d, g, thresholds) for d, g in zip(detections, ground_truths)])
    scores, classes = torch.cat(detections)[:, 4:].numpy().T
    true_classes = torch.cat(ground_truths)[:, 0].numpy()

    ap = {}
    for label in np.unique(true_classes):
        index = np.where(classes == label)[0]
        index = index[np.argsort(-scores[index], kind="stable")]

        tp = correct[index].cumsum(axis=0)                                  # (예측 수, 10)
        recall = tp / (true_classes == label).sum()
        precision = tp / np.arange(1, len(index) + 1)[:, None]
        ap[int(label)] = np.array([average_precision(recall[:, t], precision[:, t]) for t in range(len(thresholds))])

    values = np.stack(list(ap.values())) if ap else np.zeros((1, len(thresholds)))
    return {"map50": float(values[:, 0].mean()), "map50_95": float(values.mean()), "ap": ap}


def match(detection, ground_truth, thresholds):
    """예측마다 IoU 기준별로 맞았는지 판정한다. 정답 하나는 한 번만 사용한다."""
    correct = np.zeros((len(detection), len(thresholds)), dtype=bool)
    if len(detection) == 0 or len(ground_truth) == 0:
        return correct

    same_class = ground_truth[:, :1] == detection[:, 5]
    iou = (box_iou(ground_truth[:, 1:], detection[:, :4]) * same_class).numpy()     # (정답, 예측)
    for t, threshold in enumerate(thresholds):
        remaining = iou.copy()
        for p in range(len(detection)):
            best = remaining[:, p].argmax()
            if remaining[best, p] >= threshold:
                correct[p, t] = True
                remaining[best] = 0
    return correct


def average_precision(recall, precision):
    """recall 0.00 ~ 1.00의 101개 지점에서 precision을 평균한다. (COCO 방식)"""
    precision = np.maximum.accumulate(precision[::-1])[::-1]
    index = np.searchsorted(recall, np.linspace(0, 1, 101))
    return np.append(precision, 0.0)[index].mean()


def format_loss(losses):
    return " | ".join(f"{name} : {value:.4f}" for name, value in losses.items())


if __name__ == "__main__":
    main()
