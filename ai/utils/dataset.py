from random import random
from pathlib import Path

from torch.utils.data import Dataset
import yaml
from PIL import Image
import csv
from ultralytics.data.dataset import YOLODataset

# ================================================================
# Weather Dataset for UNet
# ================================================================
class WeatherDataset(Dataset):
    def __init__(self, root, orig, split, transform=None, pairs_csv="pairs.csv"):
        self.root = Path(root)
        self.orig = Path(orig)
        self.split = split
        
        self.transform = transform
        self.pairs_csv = self.root.parent / pairs_csv
        
        self.samples = self._load_samples()
        
    def __len__(self):
        return len(self.samples)
    
    def __getitem__(self, index):
        image_path, clean_path, weather_label = self.samples[index]
        
        with Image.open(image_path) as img:
            image = img.convert("RGB")
        with Image.open(clean_path) as img:
            clean_image = img.convert("RGB")
            
        if self.transform is not None:
            image, clean_image = self.transform(image, clean_image)
            
        return image, clean_image, weather_label
    
    def _load_samples(self):
        with open(self.root / "data.yaml", "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
        weather_names = config["weather_names"]

        # pairs.csv: (날씨, total 파일명) -> KIIT-MiTA 원본 파일명, 이 split 만
        source_of = {}
        with open(self.pairs_csv, "r", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                if r["split"] == self.split:
                    source_of[(r["weather"], r["image"])] = r["source"]

        samples = []
        for weather_label, weather_name in weather_names.items():
            image_dir = self.root / self.split / weather_name / "images"
            if not image_dir.is_dir():
                continue
            for image_path in sorted(image_dir.iterdir()):
                if image_path.suffix.lower() not in (".jpg", ".jpeg", ".png"):
                    continue
                source = source_of.get((weather_name, image_path.name))
                if source is None:      # pairs.csv 에 없는 파일(예: clean 폴더)은 제외
                    continue
                
                clean_path = self.orig / self.split / "images" / source
                if not clean_path.exists():
                    raise FileNotFoundError(f"[{self.split}] 정답 원본이 없습니다: {clean_path}")
                samples.append((image_path, clean_path, int(weather_label)))

        if len(samples) != len(source_of):
            raise FileNotFoundError(
                f"[{self.split}] pairs.csv {len(source_of)}행 중 total 에서 찾은 파일은 {len(samples)}개입니다. "
                f"root={self.root}, data.yaml 의 weather_names={weather_names} 를 확인하세요."
            )
        return samples
# ================================================================
# Original Dataset for YOLO Detection
# ================================================================
class OriginalDataset(YOLODataset):
    def __init__(self, root, split, **kwargs):
        root = Path(root)

        with open(root / "KIIT-MiTA.yml", "r", encoding="utf-8") as f:
            names = yaml.safe_load(f)["names"]

        kwargs.setdefault("augment", split == "train")
        super().__init__(
            img_path=str(root / split / "images"),
            data={"names": dict(enumerate(names)), "nc": len(names), "channels": 3},
            task="detect",
            **kwargs
        )

  
# ================================================================
# Weather Dataset for YOLO Detection
# ================================================================
class WeatherDetectDataset(YOLODataset):
    def __init__(self, root, split, **kwargs):
        root = Path(root)

        with open(root / "data.yaml", "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
        names = config["names"]

        kwargs.setdefault("augment", split == "train")
        super().__init__(
            img_path=[str(root / split / weather / "images")
                      for weather in config["weather_names"].values()],
            data={"names": names, "nc": len(names), "channels": 3},
            task="detect",
            **kwargs
        )


    

# ================================================================
# Restore Dataset for YOLO
# ================================================================
class RestoreDataset(WeatherDataset):

    def __getitem__(self, index):

        image_path, clean_path, weather_label = self.samples[index]

        # Weather Image
        with Image.open(image_path) as img:
            image = img.convert("RGB")

        # Check Original Image Size
        with Image.open(clean_path) as img:
            if image.size != img.size:
                raise ValueError(
                    f"Image size mismatch: {image_path} / {clean_path}"
                )

        # Original YOLO Label
        label_path = (
            self.orig / self.split / "labels"
            / clean_path.with_suffix(".txt").name
        )

        if not label_path.exists():
            raise FileNotFoundError(f"Label not found: {label_path}")

        # Transform
        if self.transform is not None:
            image = self.transform(image)

        return (
            image,
            weather_label,
            str(image_path),
            str(clean_path),
            str(label_path)
        )


if __name__ == "__main__":
    from torchvision import transforms
    from collections import Counter
    
    root = Path(__file__).resolve().parent.parent / "./dataset/total"
    orig = Path(__file__).resolve().parent.parent / "./dataset/KIIT-MiTA"
    
    train_transform = transforms.Compose([transforms.Resize((256,256)),transforms.ToTensor()])
    val_transform = transforms.Compose([transforms.Resize((256, 256)), transforms.ToTensor()])
    
    train_dataset = WeatherDataset(root, orig, split="train", transform=train_transform)    
    val_dataset   = WeatherDataset(root, orig, split="val",   transform=val_transform)
    test_dataset  = WeatherDataset(root, orig, split="test",  transform=val_transform)
    
    for split, dataset in [
        ("train", train_dataset),
        ("val", val_dataset),
        ("test", test_dataset)
        ]:
        print(f"\n[{split}]")
        print(f"Dataset Size  : {len(dataset)}")
        if len(dataset) == 0:
            print("Empty Dataset")
            continue

        labels = [label for _,_, label in dataset.samples]
        label_count = Counter(labels)
        print(f"Label Count   : {label_count}")

        image, clean_image, weather_label = dataset[36]
        
        print(f"Image Shape   : {image.shape}")
        print(f"Image Dtype   : {image.dtype}")
        print(f"Weather Label : {weather_label}")