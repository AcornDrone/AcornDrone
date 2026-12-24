import sys
from pathlib import Path
import logging
import math

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai.train.train_unet import train, validate, restore
from ai.models import build_model
from torchvision.utils import save_image

# ================================================================
# Model Test
# ================================================================
def check_model(name, loader, device):

    #-----------------------------
    # 1. Model
    #-----------------------------
    model = build_model(name, base=16, num_classes=5).to(device)

    has_cls = name == "multihead_unet"
    logger = logging.getLogger(name)

    #-----------------------------
    # 2. Criterion / Optimizer
    #-----------------------------
    optimizer = torch.optim.Adam(model.parameters(), lr=5e-4)

    rec = nn.L1Loss()
    cls = nn.CrossEntropyLoss()

    alpha = 0.1

    #-----------------------------
    # 3. Forward Hook
    #-----------------------------
    shapes = []

    def record_forward(module, inputs, outputs):

        restored, m = outputs

        assert restored.shape == inputs[0].shape

        shapes.append(tuple(m.shape))

    hook = model.register_forward_hook(record_forward)

    # 학습 전 가중치 저장
    before = model.out.weight.detach().clone()

    #-----------------------------
    # 4. Train
    #-----------------------------
    train_loss, train_psnr, train_acc = train(
        loader, model, rec, cls,
        optimizer, device, logger, alpha
    )

    # Forward 횟수 및 Bottleneck Shape 확인
    assert shapes == [(2, 128, 28, 28), (1, 128, 28, 28)], shapes

    # 가중치 업데이트 확인
    assert not torch.equal(before, model.out.weight)

    # Classification Head Gradient 확인
    if has_cls:
        assert model.classification_head.fc.weight.grad is not None

    #-----------------------------
    # 5. Validation
    #-----------------------------
    shapes.clear()

    val_loss, val_psnr, val_ssim, val_acc = validate(
        loader, model, rec, cls,
        device, logger, alpha
    )

    assert shapes == [(2, 128, 28, 28), (1, 128, 28, 28)], shapes

    hook.remove()

    # NaN, Inf 확인
    assert all(math.isfinite(v) for v in
               (train_loss, train_psnr, val_loss, val_psnr, val_ssim))

    #-----------------------------
    # 6. Restore
    #-----------------------------
    images, clean_images, targets = next(iter(loader))

    restored_images, labels = restore(model, images, device)

    assert restored_images.shape == images.shape
    assert 0 <= restored_images.min() and restored_images.max() <= 1
    
    
    save_dir = Path(__file__).resolve().parent / "results" / name
    save_dir.mkdir(parents=True, exist_ok=True)

    for i in range(images.size(0)):

        save_image(images[i],          save_dir / f"input_{i}.png")
        save_image(restored_images[i], save_dir / f"restored_{i}.png")
        save_image(clean_images[i],    save_dir / f"clean_{i}.png")
    #-----------------------------
    # 7. Check Classification
    #-----------------------------
    if has_cls:

        assert 0 <= train_acc <= 100
        assert 0 <= val_acc <= 100

        assert labels.shape == (len(images),)
        assert 0 <= labels.min() and labels.max() < 5

    else:

        assert train_acc is None
        assert val_acc is None
        assert labels is None

    print(f"[PASS] {name} | shape={tuple(restored_images.shape)} | labels={labels}")


# ================================================================
# Main
# ================================================================
if __name__ == "__main__":
    logging.basicConfig(
    level=logging.INFO,
    format="%(message)s"
    )
    torch.manual_seed(42)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    #-----------------------------
    # 1. Dummy Dataset
    #-----------------------------
    clean = torch.rand(3, 3, 224, 224)

    images = clean * 0.6 + 0.4

    targets = torch.tensor([0, 2, 4])

    #-----------------------------
    # 2. DataLoader
    #-----------------------------
    dataset = TensorDataset(images, clean, targets)

    loader = DataLoader(dataset, batch_size=2)

    #-----------------------------
    # 3. Model Test
    #-----------------------------
    for name in ("unet", "multihead_unet"):

        check_model(name, loader, device)