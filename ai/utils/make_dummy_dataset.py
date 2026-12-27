"""KIIT-MiTA, total과 폴더 구조가 같은 더미 데이터셋을 만든다.

dataset/dummy/
|-- pairs.csv                       total 이미지와 KIIT-MiTA 원본의 짝 (clean 포함 5종)
|-- KIIT-MiTA/
|   |-- KIIT-MiTA.yml
|   +-- train, valid, test / images, labels
+-- total/
    |-- data.yaml
    +-- train, valid, test / clean, dark, dust, fog, rain / images, labels

python ai/utils/make_dummy_dataset.py
python ai/utils/make_dummy_dataset.py --train 1000 --valid 100 --test 100
"""
import argparse
import csv
import math
import shutil
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFilter

OBJECTS  = ["circle", "square", "triangle", "star", "cross", "ring", "diamond"]
WEATHERS = ["clean", "dark", "dust", "fog", "rain"]
SPLITS   = ["train", "valid", "test"]
SIZES    = [(320, 320), (416, 320), (320, 416), (384, 288)]     # (width, height)


# ================================================================
# Object
# ================================================================
def polygon(center, radius, points, inner=1.0, rotation=-90):
    """정다각형의 꼭짓점. inner < 1이면 별 모양"""
    count = points * 2 if inner < 1 else points
    vertices = []
    for i in range(count):
        r = radius * (inner if inner < 1 and i % 2 else 1)
        angle = math.radians(rotation + 360 * i / count)
        vertices.append((center[0] + r * math.cos(angle), center[1] + r * math.sin(angle)))
    return vertices


def draw_mask(name, size, center, r):
    """객체 모양만 흰색인 mask를 그린다."""
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    x, y = center
    if name == "circle":
        draw.ellipse((x - r, y - r, x + r, y + r), fill=255)
    elif name == "square":
        draw.rectangle((x - r, y - r, x + r, y + r), fill=255)
    elif name == "triangle":
        draw.polygon(polygon(center, r, 3), fill=255)
    elif name == "star":
        draw.polygon(polygon(center, r, 5, inner=0.45), fill=255)
    elif name == "cross":
        draw.rectangle((x - r, y - r * 0.3, x + r, y + r * 0.3), fill=255)
        draw.rectangle((x - r * 0.3, y - r, x + r * 0.3, y + r), fill=255)
    elif name == "ring":
        draw.ellipse((x - r, y - r, x + r, y + r), fill=255)
        draw.ellipse((x - r * 0.55, y - r * 0.55, x + r * 0.55, y + r * 0.55), fill=0)
    elif name == "diamond":
        draw.polygon([(x, y - r), (x + r * 0.65, y), (x, y + r), (x - r * 0.65, y)], fill=255)
    return mask


def overlaps(box, others, margin=4):
    return any(box[0] < o[2] + margin and o[0] < box[2] + margin and
               box[1] < o[3] + margin and o[1] < box[3] + margin for o in others)


# ================================================================
# Clean Image / Label
# ================================================================
def make_background(size, rng):
    """부드러운 얼룩과 잡음이 있는 배경"""
    width, height = size
    base = rng.integers(60, 190, 3)
    blobs = np.clip(base + rng.integers(-45, 46, (6, 6, 3)), 0, 255).astype(np.uint8)
    image = np.asarray(Image.fromarray(blobs).resize((width, height), Image.Resampling.BICUBIC), np.float32)
    image = image + rng.normal(0, 5, (height, width, 1))
    return Image.fromarray(np.clip(image, 0, 255).astype(np.uint8))


def make_clean(size, class_ids, rng):
    """이미지와 YOLO 라벨 (class, x, y, w, h 비율)을 만든다."""
    width, height = size
    image = make_background(size, rng)
    boxes, labels = [], []

    for class_id in class_ids:
        for _ in range(100):        # 다른 객체와 겹치지 않는 위치를 찾을 때까지 반복
            r = int(rng.integers(14, 56))
            center = (int(rng.integers(r + 2, width - r - 2)), int(rng.integers(r + 2, height - r - 2)))
            mask = draw_mask(OBJECTS[class_id], size, center, r)
            box = mask.getbbox()    # 실제로 칠해진 영역이므로 라벨이 모양과 정확히 맞는다
            if not overlaps(box, boxes):
                break
        else:
            continue

        # 배경과 구분되는 색
        background = np.asarray(image)[center[1], center[0]].astype(int)
        color = rng.integers(0, 256, 3)
        while np.abs(color - background).sum() < 200:
            color = rng.integers(0, 256, 3)

        image.paste(tuple(int(c) for c in color), mask=mask)
        boxes.append(box)
        x1, y1, x2, y2 = box
        labels.append((class_id, (x1 + x2) / 2 / width, (y1 + y2) / 2 / height,
                       (x2 - x1) / width, (y2 - y1) / height))
    return image, labels


# ================================================================
# Weather
# ================================================================
def add_weather(image, weather, rng):
    """객체 위치는 그대로 두고 환경만 바꾼다."""
    x = np.asarray(image, np.float32)
    height, width = x.shape[:2]

    if weather == "dark":
        x = 255 * (x / 255) ** 1.3 * rng.uniform(0.2, 0.4) + rng.normal(0, 4, x.shape)

    elif weather == "dust":
        t = rng.uniform(0.4, 0.6)
        x = x * t + np.array([205, 165, 100]) * (1 - t) + rng.normal(0, 5, (height, width, 1))

    elif weather == "fog":          # 위쪽(먼 곳)일수록 짙은 안개
        t = np.linspace(rng.uniform(0.25, 0.4), rng.uniform(0.55, 0.75), height)[:, None, None]
        x = x * t + 225 * (1 - t)

    elif weather == "rain":
        streaks = Image.new("L", (width, height), 0)
        draw = ImageDraw.Draw(streaks)
        slant = rng.uniform(-0.3, 0.3)
        for _ in range(int(width * height / 700)):
            left, top, length = rng.integers(0, width), rng.integers(-20, height), rng.integers(10, 28)
            draw.line((left, top, left + slant * length, top + length), fill=int(rng.integers(90, 200)))
        streaks = np.asarray(streaks.filter(ImageFilter.GaussianBlur(0.6)), np.float32)[..., None] / 255
        x = x * 0.75 + 25
        x = x * (1 - streaks) + 235 * streaks

    return Image.fromarray(np.clip(x, 0, 255).astype(np.uint8))


# ================================================================
# Save
# ================================================================
def save_sample(folder, stem, image, labels):
    image.save(folder / "images" / f"{stem}.jpeg", quality=95)
    lines = [f"{c} {x:.6f} {y:.6f} {w:.6f} {h:.6f}" for c, x, y, w, h in labels]
    (folder / "labels" / f"{stem}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def save_yaml(path, config):
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(config, f, allow_unicode=True, sort_keys=False)


def make_folders(root, folders):
    for folder in folders:
        for name in ("images", "labels"):
            (root / folder / name).mkdir(parents=True)


def main():
    parser = argparse.ArgumentParser(description="더미 데이터셋 생성")
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "dataset" / "dummy")
    parser.add_argument("--train", type=int, default=200, help="train 이미지 수")
    parser.add_argument("--valid", type=int, default=40)
    parser.add_argument("--test",  type=int, default=40)
    parser.add_argument("--seed",  type=int, default=42)
    parser.add_argument("--overwrite", action="store_true", help="기존 더미 데이터를 지우고 다시 생성")
    args = parser.parse_args()

    #-----------------------------
    # 1. Directory
    #-----------------------------
    orig, total = args.output / "KIIT-MiTA", args.output / "total"
    if orig.exists() or total.exists():
        # 이 스크립트가 만든 폴더(dummy_ 이미지)일 때만 삭제
        if not args.overwrite:
            parser.error(f"이미 있습니다: {args.output} (다시 만들려면 --overwrite)")
        if any(not path.name.startswith("dummy_") for path in args.output.rglob("*.jpeg")):
            parser.error(f"더미가 아닌 이미지가 있어 삭제하지 않습니다: {args.output}")
        shutil.rmtree(orig, ignore_errors=True)
        shutil.rmtree(total, ignore_errors=True)
    make_folders(orig, SPLITS)
    make_folders(total, [f"{split}/{weather}" for split in SPLITS for weather in WEATHERS])

    #-----------------------------
    # 2. Image / Label
    #-----------------------------
    rng = np.random.default_rng(args.seed)
    pairs, number = [], 0

    for split in SPLITS:
        count = getattr(args, split)
        # 환경은 정확히 균등하게, 원본 한 장은 환경 하나에만 사용 (실제 total과 같은 방식)
        weathers = rng.permutation([WEATHERS[i % len(WEATHERS)] for i in range(count)])
        class_queue = []

        for weather in weathers:
            number += 1
            class_ids = []
            for _ in range(rng.integers(1, 5)):             # 이미지마다 객체 1~4개, 클래스는 균등하게
                if not class_queue:
                    class_queue = list(rng.permutation(len(OBJECTS)))
                class_ids.append(int(class_queue.pop()))

            size = SIZES[rng.integers(len(SIZES))]
            image, labels = make_clean(size, class_ids, rng)

            source, name = f"dummy_{number:04d}", f"dummy_{number:04d}_{weather}"
            save_sample(orig / split, source, image, labels)
            save_sample(total / split / weather, name, add_weather(image, weather, rng), labels)
            pairs.append([split, f"{source}.jpeg", weather, f"{name}.jpeg",
                          f"KIIT-MiTA/{split}/images/{source}.jpeg"])

    #-----------------------------
    # 3. pairs.csv / YAML
    #-----------------------------
    with open(args.output / "pairs.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["split", "source", "weather", "image", "clean"])
        writer.writerows(pairs)

    save_yaml(orig / "KIIT-MiTA.yml", {
        "names": OBJECTS, "nc": len(OBJECTS),
        "train": "train/images", "val": "valid/images", "test": "test/images"})
    save_yaml(total / "data.yaml", {
        "train": [f"train/{weather}/images" for weather in WEATHERS],
        "val"  : [f"valid/{weather}/images" for weather in WEATHERS],
        "test" : [f"test/{weather}/images" for weather in WEATHERS],
        "nc": len(OBJECTS), "names": dict(enumerate(OBJECTS)),
        "weather_nc": len(WEATHERS), "weather_names": dict(enumerate(WEATHERS))})

    print(f"Saved: {args.output}")
    print(f"Images: train {args.train} | valid {args.valid} | test {args.test} | pairs {len(pairs)}")


if __name__ == "__main__":
    main()
