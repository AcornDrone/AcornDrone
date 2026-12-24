import sys
from pathlib import Path
import csv
import shutil

import torch
import torch.nn as nn
import yaml

from torch.utils.data import DataLoader
from torchvision.transforms import v2 as transforms
from torchvision.utils import save_image

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai.models import build_model
from ai.utils.dataset import RestoreDataset
from ai.train.train_unet import restore

# ================================================================
# Load Model
# ================================================================
def load_model(checkpoint_path, device):

    checkpoint = torch.load(
        checkpoint_path,
        map_location=device,
        weights_only=True
    )

    model = build_model(
        name=checkpoint["model_name"],
        base=checkpoint["base"],
        num_classes=checkpoint["num_classes"]
    )

    model.load_state_dict(checkpoint["model"])
    model.to(device)
    model.eval()

    return model

# ================================================================
# Restore Original Size
# ================================================================
@torch.no_grad()
def restore_original_size(model, images, device):

    height, width = images.shape[-2:]

    # Padding
    pad_h = (-height) % 8
    pad_w = (-width) % 8

    padding = nn.ReplicationPad2d((0, pad_w, 0, pad_h))

    images = padding(images)

    # Restore
    restored_images, labels = restore(model, images, device)

    # Remove Padding
    restored_images = restored_images[:, :, :height, :width]

    return restored_images, labels

# ================================================================
# Create YOLO Dataset
# ================================================================
@torch.no_grad()
def create_dataset(model, loader, save_dir, split, device, writer):

    model.eval()

    for batch_idx, batch in enumerate(loader):

        images, targets, image_paths, clean_paths, label_paths = batch

        # Restore
        restored_images, labels = restore_original_size(
            model, images, device
        )

        for i in range(images.size(0)):

            image_path = Path(image_paths[i])
            clean_path = Path(clean_paths[i])
            label_path = Path(label_paths[i])

            # Weather Name
            weather = image_path.parent.parent.name

            # Save Directory
            image_dir = save_dir / "images" / split / weather
            label_dir = save_dir / "labels" / split / weather

            image_dir.mkdir(parents=True, exist_ok=True)
            label_dir.mkdir(parents=True, exist_ok=True)

            # File Name
            image_name = image_path.stem + ".png"
            label_name = image_path.stem + ".txt"

            image_dst = image_dir / image_name
            label_dst = label_dir / label_name

            if image_dst.exists() or label_dst.exists():
                raise FileExistsError(f"Duplicate sample: {image_dst}")

            # Save Restored Image
            save_image(restored_images[i], image_dst)

            # Copy Original YOLO Label
            shutil.copy2(label_path, label_dst)

            # Save Metadata
            predicted = labels[i].item() if labels is not None else None

            writer.writerow([
                split,
                weather,
                image_path.name,
                clean_path.name,
                targets[i].item(),
                predicted,
                str(image_dst.relative_to(save_dir)),
                str(label_dst.relative_to(save_dir))
            ])

        print(f"[{split}] [{batch_idx + 1}/{len(loader)}]")
        
# ================================================================
# Create YOLO YAML
# ================================================================
def create_yaml(orig_dir, save_dir):

    yaml_path = orig_dir / "KIIT-MiTA.yml"

    with open(yaml_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    names = config["names"]

    data = {
        "path"  : save_dir.resolve().as_posix(),
        "train" : "images/train",
        "val"   : "images/val",
        "test"  : "images/test",
        "nc"    : len(names),
        "names" : names
    }

    with open(save_dir / "data.yaml", "w", encoding="utf-8") as f:
        yaml.safe_dump(
            data,
            f,
            allow_unicode=True,
            sort_keys=False
        )
        
# ================================================================
# Main
# ================================================================
def main():

    #-----------------------------
    # 1. Device
    #-----------------------------
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    #-----------------------------
    # 2. Path
    #-----------------------------
    base_dir = Path(__file__).resolve().parent

    data_dir = base_dir / "dataset" / "total"
    orig_dir = base_dir / "dataset" / "KIIT-MiTA"
    save_dir = base_dir / "dataset" / "restored"

    checkpoint_path = base_dir / "checkpoints" / "model_best.pth"

    # 기존 결과 덮어쓰기 방지
    save_dir.mkdir(parents=True, exist_ok=False)

    #-----------------------------
    # 3. Load Model
    #-----------------------------
    model = load_model(checkpoint_path, device)

    #-----------------------------
    # 4. Transform
    #-----------------------------
    transform = transforms.Compose([
        transforms.ToImage(),
        transforms.ToDtype(torch.float32, scale=True)
    ])

    #-----------------------------
    # 5. Create Dataset
    #-----------------------------
    with open(save_dir / "metadata.csv", "w",
              newline="", encoding="utf-8-sig") as f:

        writer = csv.writer(f)

        writer.writerow([
            "split",
            "weather",
            "image",
            "source",
            "weather_target",
            "weather_prediction",
            "restored_image",
            "object_label"
        ])

        for split in ["train", "val", "test"]:

            dataset = RestoreDataset(
                root=data_dir,
                orig=orig_dir,
                split=split,
                transform=transform
            )

            if len(dataset) == 0:
                raise ValueError(f"Empty dataset: {split}")

            loader = DataLoader(
                dataset,
                batch_size=1,
                shuffle=False,
                num_workers=0
            )

            create_dataset(
                model, loader, save_dir, split, device, writer
            )

    #-----------------------------
    # 6. Create YAML
    #-----------------------------
    create_yaml(orig_dir, save_dir)

    print("YOLO Dataset Creation Complete!")


if __name__ == "__main__":
    main()