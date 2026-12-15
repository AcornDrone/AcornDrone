from random import random
import cv2
import torch
import numpy as np
from pathlib import Path



BASE = Path(__file__).resolve().parent
DATASET = BASE / "data_set"
WEATHER_DIR = DATASET / "weather"
# WEATHERS = ["dark", "dust", "fog", "rain"]
# W2I = {w: i for i, w in enumerate(WEATHERS)}
IMG_EXTS = [".jpg", ".jpeg", ".png"]

def find_pairs(split, limit=0, data="synth"):
    """split(train/val/test)의 (입력 경로, 정답 경로, 환경) 목록을 반환"""
    pairs = []
    for name in (["synth", "gan"] if data == "both" else [data]):
        csv_path, root, how = DATA_SOURCES[name]
        if not csv_path.exists():
            print(f"[오류] {csv_path} 가 없습니다. 먼저 {how} 를 실행하세요.")
            continue
        per_weather = {w: 0 for w in WEATHERS}
        with open(csv_path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                w = r["weather"]
                if r["split"] != split or w not in per_weather:
                    continue
                if limit and per_weather[w] >= limit:
                    continue
                inp = root / w / split / "images" / r["image"]
                tgt = DATASET / r["clean"]                     # 정답: KIIT-MiTA 원본
                if inp.exists() and tgt.exists():
                    pairs.append((inp, tgt, w))
                    per_weather[w] += 1
        if data == "both":
            print(f"  {name} {split}: " + ", ".join(f"{w} {n}" for w, n in per_weather.items()))
    return pairs


# class PairDataset(Dataset):
#     """
#     학습: 같은 위치를 잘라낸 패치 + 뒤집기 / 평가: 고정 크기로 줄인 전체 이미지
#     use_prior=True 이면 입력이 7채널: [원래 입력 3 | 고전 기법 결과 P 3 | 신뢰도 C 1]
#     """

#     def __init__(self, pairs, split, train, crop=128, eval_size=256, repeat=1, identity=0.0, use_prior=False):
#         self.pairs = pairs
#         self.split = split
#         self.train = train
#         self.identity = identity  # 학습 때 이 확률로 입력을 깨끗한 원본으로 바꿈 ("맑으면 그대로 두기" 학습)
#         self.crop = crop
#         self.eval_size = eval_size
#         self.repeat = repeat
#         self.use_prior = use_prior

#     def __len__(self):
#         return len(self.pairs) * (self.repeat if self.train else 1)

#     def __getitem__(self, idx):
#         inp_path, tgt_path, weather = self.pairs[idx % len(self.pairs)]
#         identity = self.train and random.random() < self.identity
#         y = read_image(tgt_path)
#         x = y.copy() if identity else read_image(inp_path)   # 입력 = 정답: 악천후가 없으면 바꾸지 않아야 함
#         layers = [x, y]
#         if self.use_prior:
#             p_path, c_path = cache_paths(inp_path, self.split, weather, identity)
#             P, C = read_image(p_path), read_image(c_path, cv2.IMREAD_GRAYSCALE)
#             h, w = P.shape[:2]
#             layers = [cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA) if a.shape[:2] != (h, w) else a
#                       for a in layers] + [P, C]

#         if self.train:
#             h, w = layers[0].shape[:2]
#             if min(h, w) < self.crop:  # 너무 작은 이미지는 키움
#                 s = self.crop / min(h, w)
#                 size = (int(w * s) + 1, int(h * s) + 1)
#                 layers = [cv2.resize(a, size) for a in layers]
#                 h, w = layers[0].shape[:2]
#             top, left = random.randint(0, h - self.crop), random.randint(0, w - self.crop)
#             layers = [a[top:top + self.crop, left:left + self.crop] for a in layers]
#             if random.random() < 0.5:
#                 layers = [a[:, ::-1] for a in layers]
#             if random.random() < 0.5:
#                 layers = [a[::-1] for a in layers]
#         else:
#             size = (self.eval_size, self.eval_size)
#             layers = [cv2.resize(a, size, interpolation=cv2.INTER_AREA) for a in layers]

#         x, y = to_tensor(layers[0]), to_tensor(layers[1])
#         if self.use_prior:
#             x = torch.cat([x, to_tensor(layers[2]), to_tensor(layers[3])], dim=0)
#         return x, y, W2I[weather]




from torch.utils.data import Dataset
import yaml
from PIL import Image
class WeatherDataset2(Dataset):
    def __init__(self, root, orig, split, transform=None):
        self.root = Path(root)
        self.orig = Path(orig)
        self.split = split
        # self.samples = samples
        self.samples = self._load_samples()
        self.transform = transform
        
    def __len__(self):
        return len(self.samples)
    
    def __getitem__(self, index):
        image_path, weather_label = self.samples[index]
        
        with Image.open(image_path) as img:
            image = img.convert("RGB")
        
        if self.transform is not None:
            image = self.transform(image)
            
        return image, clean_image, weather_label
    
    def _load_samples(self):
        samples = []
        with open(self.root / "data.yaml", "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
        weather_names = config["weather_names"]
        
        assert 1==2
        for weather_label, weather_name in weather_names.items():
            image_dir = self.root / self.split / weather_name / "images"
            if not image_dir.is_dir():
                continue
            for image_path in sorted(image_dir.iterdir()):
                if image_path.suffix.lower() in (".jpg", ".jpeg", ".png"):
                    samples.append((image_path, int(weather_label)))
        return samples
import csv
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