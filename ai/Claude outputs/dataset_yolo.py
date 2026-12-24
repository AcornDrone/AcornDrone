"""PyTorch로 직접 구현한 detection Dataset."""
from pathlib import Path

import torch
import torch.nn.functional as F
import yaml
from PIL import Image
from torch.utils.data import Dataset
from torchvision import tv_tensors

IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png")


class DetectionDataset(Dataset):
    """YOLO 형식(class, x, y, w, h 비율) 라벨을 읽는다.

    root/split/images           KIIT-MiTA 처럼 날씨 구분이 없는 데이터
    root/split/날씨/images      total 처럼 YAML에 weather_names가 있는 데이터

    반환: image, target
        target["boxes"]   (M, 4) x1, y1, x2, y2 (pixel)
        target["labels"]  (M,)   클래스 번호
        target["weather"] 날씨 번호. 날씨 구분이 없으면 -1
    """
    def __init__(self, root, split, transform=None):
        self.root = Path(root)
        self.split = split
        self.transform = transform

        self.names, self.weather_names = self._load_config()
        self.samples = self._load_samples()

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, index):
        image_path, label_path, weather_label = self.samples[index]

        with Image.open(image_path) as img:
            image = img.convert("RGB")
        boxes, labels = self._load_labels(label_path, *image.size)

        # torchvision v2 transform이 이미지와 박스를 함께 변환한다
        target = {
            "boxes"  : tv_tensors.BoundingBoxes(boxes, format="XYXY", canvas_size=(image.height, image.width)),
            "labels" : labels,
            "weather": weather_label,
        }
        if self.transform is not None:
            image, target = self.transform(image, target)
        return image, target

    def _load_config(self):
        paths = [*self.root.glob("*.yaml"), *self.root.glob("*.yml")]
        if len(paths) != 1:
            raise FileNotFoundError(f"{self.root}에 YAML 파일이 하나 있어야 합니다: {paths}")
        with open(paths[0], "r", encoding="utf-8-sig") as f:
            config = yaml.safe_load(f)

        names = config["names"]
        names = names if isinstance(names, dict) else dict(enumerate(names))
        return names, config.get("weather_names")

    def _load_samples(self):
        if self.weather_names is None:
            folders = [(self.root / self.split, -1)]
        else:
            folders = [(self.root / self.split / name, int(label)) for label, name in self.weather_names.items()]

        samples = []
        for folder, weather_label in folders:
            for image_path in sorted((folder / "images").iterdir()):
                if image_path.suffix.lower() not in IMAGE_SUFFIXES:
                    continue
                label_path = folder / "labels" / f"{image_path.stem}.txt"
                if not label_path.is_file():
                    raise FileNotFoundError(f"라벨이 없습니다: {label_path}")
                samples.append((image_path, label_path, weather_label))
        return samples

    @staticmethod
    def _load_labels(path, width, height):
        with open(path, "r", encoding="utf-8") as f:
            rows = [[float(value) for value in line.split()] for line in f if line.strip()]
        rows = torch.tensor(rows).view(-1, 5)

        center, size = rows[:, 1:3], rows[:, 3:5]
        boxes = torch.cat([center - size / 2, center + size / 2], dim=1)
        return boxes * torch.tensor([width, height, width, height]), rows[:, 0].long()


def collate_fn(batch):
    """크기가 다른 이미지를 오른쪽과 아래에 회색을 채워 한 batch로 묶는다.

    반환
        images  (B, 3, H, W)  H와 W는 32의 배수
        targets (M, 6)        batch 안의 이미지 번호, class, x1, y1, x2, y2
        weather (B,)
    """
    height = max(image.shape[-2] for image, _ in batch)
    width  = max(image.shape[-1] for image, _ in batch)
    height, width = [(size + 31) // 32 * 32 for size in (height, width)]

    images, targets = [], []
    for i, (image, target) in enumerate(batch):
        h, w = image.shape[-2:]
        images.append(F.pad(image.as_subclass(torch.Tensor), (0, width - w, 0, height - h), value=114 / 255))

        boxes = target["boxes"].as_subclass(torch.Tensor)
        labels = target["labels"][:, None].float()
        targets.append(torch.cat([torch.full_like(labels, i), labels, boxes], dim=1))

    weather = torch.tensor([target["weather"] for _, target in batch])
    return torch.stack(images), torch.cat(targets), weather
