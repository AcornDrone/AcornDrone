"""합성 도형으로 격자 예측을 실습한다. 외부 이미지와 라벨 파일은 읽지 않는다."""

import argparse
import sys
from pathlib import Path

import torch
from torch.utils.data import DataLoader, TensorDataset

if not __package__ or __package__ == "train":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ai.models.yolo import CELL, COLORS, GRID, SIZE, CustomYOLO, compute_loss


def make_shapes(count, seed):
    """검은 바탕에 RGB 사각형 하나를 그리고 정답 격자를 함께 만든다."""
    rng = torch.Generator().manual_seed(seed)
    images = torch.zeros(count, 3, SIZE, SIZE)
    targets = torch.zeros(count, GRID, GRID, 6)

    def draw(limit):
        return torch.randint(limit, (1,), generator=rng).item()

    for i in range(count):
        row, col = draw(GRID), draw(GRID)
        color = draw(len(COLORS))
        width, height = 2 + draw(5), 2 + draw(5)
        left, top = draw(CELL - width + 1), draw(CELL - height + 1)
        x, y = col * CELL + left, row * CELL + top
        images[i, color, y:y + height, x:x + width] = 1
        targets[i, row, col] = torch.tensor([
            1, (left + width / 2) / CELL, (top + height / 2) / CELL,
            width / CELL, height / CELL, color,
        ])
    return TensorDataset(images, targets)


def train(loader, model, optimizer, device):
    model.train()
    sums = {}
    for images, targets in loader:
        images, targets = images.to(device), targets.to(device)
        optimizer.zero_grad(set_to_none=True)
        output = model(images)
        losses = compute_loss(output, targets)
        losses["total"].backward()
        optimizer.step()
        for key, value in losses.items():
            sums[key] = sums.get(key, 0.0) + value.detach().item() * len(images)
    return {key: value / len(loader.dataset) for key, value in sums.items()}


@torch.no_grad()
def validate(loader, model, device):
    model.eval()
    total_loss = 0.0
    correct = 0
    for images, targets in loader:
        images, targets = images.to(device), targets.to(device)
        output = model(images)
        total_loss += compute_loss(output, targets)["total"].item() * len(images)

        # 한 장에 도형 하나이므로 점수가 가장 높은 칸만 확인한다.
        scores = output.flatten(1, 2)
        truth = targets.flatten(1, 2)
        index = torch.arange(len(images), device=device)
        cell = scores[..., 0].argmax(dim=1)
        expected = truth[..., 0].argmax(dim=1)
        color = scores[index, cell, 5:].argmax(dim=1)
        correct += ((cell == expected) & (color == truth[index, expected, 5])).sum().item()

    size = len(loader.dataset)
    return total_loss / size, correct / size


def main():
    # 1. Arguments & Device
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("-b", "--batch_size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=0.003)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--check_imports", action="store_true")
    args = parser.parse_args()
    if args.check_imports:
        print("PyTorch", torch.__version__, "| CustomYOLO OK")
        return
    if min(args.epochs, args.batch_size, args.lr) <= 0:
        parser.error("epochs, batch_size, lr must be positive")
    torch.manual_seed(args.seed)
    device = torch.device(args.device)

    # 2. Dataset & DataLoader
    train_set = make_shapes(1024, args.seed)
    val_set = make_shapes(256, args.seed + 1)
    train_loader = DataLoader(train_set, batch_size=args.batch_size, shuffle=True)
    val_loader = DataLoader(val_set, batch_size=args.batch_size)

    # 3. Model & Optimizer
    model = CustomYOLO().to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)

    # 4. Train & Validation
    for epoch in range(1, args.epochs + 1):
        losses = train(train_loader, model, optimizer, device)
        val_loss, accuracy = validate(val_loader, model, device)
        print(f"Epoch {epoch:02d}/{args.epochs} | Train {losses['total']:.4f} "
              f"(presence {losses['presence']:.4f}, box {losses['box']:.4f}, "
              f"color {losses['color']:.4f}) | Val {val_loss:.4f} "
              f"| Cell+color {accuracy:.1%}")


if __name__ == "__main__":
    main()
