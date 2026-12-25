"""U-Net + YOLO 직렬/병렬 테스트에서 같이 쓰는 함수

- test/test_pipeline_serial.py   : 원본 -> U-Net 복원 -> 복원본으로 YOLO
- test/test_pipeline_parallel.py : 원본 -> YOLO 와 원본 -> U-Net 을 동시에 돌리고,
                                   원본에서 찾은 박스를 복원본 위에 그림

로컬과 Colab 에서 같은 명령으로 돌아가도록, 경로는 ai 폴더 기준 상대 경로 또는 절대 경로를 받는다.
"""
import argparse
import csv
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
import torch

AI_ROOT = Path(__file__).resolve().parents[1]          # AcornDrone/ai
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


# ---------------------------------------------------------------- 인자
def build_parser(mode):
    parser = argparse.ArgumentParser(description=f"U-Net + YOLO {mode} pipeline test")
    parser.add_argument("--unet", type=str, default=None,
                        help="U-Net 체크포인트(.pth). ai 폴더 기준 상대 경로 또는 절대 경로")
    parser.add_argument("--unet_random", action="store_true",
                        help="가중치 없이 학습 안 된 U-Net 으로 흐름만 확인 (결과 이미지는 의미 없음)")
    parser.add_argument("--yolo", type=str, default="yolo_best.pt", help="YOLO 가중치 (기본 ai/yolo_best.pt)")
    parser.add_argument("--input", type=str, default="dataset/total/test",
                        help="이미지 폴더(하위 폴더 포함) 또는 이미지 파일 1장")
    parser.add_argument("--data_yaml", type=str, default=None,
                        help="weather_names 가 들어 있는 data.yaml (없으면 clean/dark/dust/fog/rain)")
    parser.add_argument("--result_dir", type=str, default="results/pipeline")
    parser.add_argument("--run_name", type=str, default=None, help="결과 폴더 이름 (기본: 시각)")
    parser.add_argument("--limit", type=int, default=0, help="앞에서부터 N장만 (0이면 전부)")
    parser.add_argument("--conf", type=float, default=0.25, help="YOLO 신뢰도 기준")
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--device", type=str, default="auto", help="auto, cpu, cuda, cuda:0")
    parser.add_argument("--no_compare", action="store_true", help="비교 이미지 저장 안 함")
    return parser


def parse_args(mode):
    parser = build_parser(mode)
    args = parser.parse_args()
    if not args.unet and not args.unet_random:
        parser.error("--unet 경로를 주거나, 흐름만 확인하려면 --unet_random 을 붙이세요.")
    if args.limit < 0 or not 0 <= args.conf <= 1:
        parser.error("limit 은 0 이상, conf 는 0~1 이어야 합니다.")
    return args


def resolve(path):
    """절대 경로는 그대로, 상대 경로는 ai 폴더 기준"""
    p = Path(path)
    return p if p.is_absolute() else AI_ROOT / p


def pick_device(name):
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    return torch.device(name)


# ---------------------------------------------------------------- 입력
def list_images(input_path, limit=0):
    path = resolve(input_path)
    if path.is_file():
        images = [path]
    elif path.is_dir():
        images = sorted(p for p in path.rglob("*") if p.suffix.lower() in IMAGE_EXTS)
    else:
        raise FileNotFoundError(path)
    if not images:
        raise FileNotFoundError(f"이미지가 없습니다: {path}")
    return images[:limit] if limit else images


def load_weather_names(data_yaml, count):
    if data_yaml:
        import yaml
        with resolve(data_yaml).open(encoding="utf-8-sig") as f:
            raw = yaml.safe_load(f).get("weather_names")
        if raw:
            return [str(raw[i]) for i in range(len(raw))]
    from ai.models.unet import WEATHERS
    return WEATHERS[:count]


# ---------------------------------------------------------------- 모델
def load_unet(args, device):
    """U-Net 불러오기. 반환: (model, 클래스 수)"""
    from ai.models.unet import build_model
    if args.unet_random:
        torch.manual_seed(42)
        model = build_model("multihead_unet", base=4, num_classes=5)
        num_classes = 5
    else:
        path = resolve(args.unet)
        if not path.is_file():
            raise FileNotFoundError(path)
        ckpt = torch.load(path, map_location="cpu", weights_only=True)
        model = build_model(name=ckpt["model_name"], base=ckpt["base"], num_classes=ckpt["num_classes"])
        model.load_state_dict(ckpt["model"])
        num_classes = ckpt["num_classes"]
    return model.to(device).eval(), num_classes


def load_yolo(args):
    from ultralytics import YOLO
    path = resolve(args.yolo)
    if not path.is_file():
        raise FileNotFoundError(path)
    return YOLO(str(path))


# ---------------------------------------------------------------- 추론
def sync(device):
    if device.type == "cuda":
        torch.cuda.synchronize(device)


def restore(unet, device, image_path):
    """U-Net 복원. 반환: (복원 이미지 BGR uint8, 날씨 번호 또는 None, 걸린 시간 ms)

    ai/test/test_unet.py 의 restore_img() 를 그대로 쓴다.
    restore_img 는 복원본을 원본과 같은 크기로 잘라서 돌려주므로, 병렬에서 박스 좌표를 그대로 쓸 수 있다.
    """
    from ai.test.test_unet import restore_img
    start = time.perf_counter()
    restored, weather = restore_img(str(image_path), unet, device)
    sync(device)
    elapsed = (time.perf_counter() - start) * 1000
    rgb = (restored[0].clamp(0, 1).permute(1, 2, 0).cpu().numpy() * 255).round().astype(np.uint8)
    weather_id = int(weather.item()) if weather is not None else None
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), weather_id, elapsed


def detect(yolo, source, args, device):
    """YOLO 탐지. source 는 이미지 경로 또는 BGR 배열. 반환: (Results, 걸린 시간 ms)"""
    start = time.perf_counter()
    result = yolo.predict(source=source, conf=args.conf, imgsz=args.imgsz,
                          device=str(device), verbose=False)[0]
    sync(device)
    return result, (time.perf_counter() - start) * 1000


# ---------------------------------------------------------------- 저장
def read_bgr(path):
    """한글 경로도 읽을 수 있게 np.fromfile 사용"""
    image = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"이미지를 읽을 수 없습니다: {path}")
    return image


def write_jpg(path, image):
    """한글 경로도 저장할 수 있게 imencode + tofile 사용"""
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(".jpg", image)
    if not ok:
        raise ValueError(f"저장 실패: {path}")
    buf.tofile(str(path))


def labeled(image, text):
    """이미지 위에 영어 제목 띠를 붙인다 (cv2 는 한글을 못 그림)"""
    bar = np.full((32, image.shape[1], 3), 30, dtype=np.uint8)
    cv2.putText(bar, text, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    return np.vstack([bar, image])


def compare_image(panels):
    """[(이미지, 제목), ...] 을 가로로 붙인다. 높이가 다르면 첫 이미지 높이에 맞춘다."""
    height = panels[0][0].shape[0]
    row = []
    for image, title in panels:
        if image.shape[0] != height:
            scale = height / image.shape[0]
            image = cv2.resize(image, (round(image.shape[1] * scale), height))
        row.append(labeled(image, title))
    return np.hstack(row)


def box_summary(result, names):
    classes = [names[int(c)] for c in result.boxes.cls.tolist()] if result.boxes is not None else []
    counts = Counter(classes)
    return len(classes), ";".join(f"{k}:{v}" for k, v in sorted(counts.items()))


def make_result_dir(args, mode):
    run = args.run_name or datetime.now().strftime("%Y%m%d_%H%M%S")
    out = resolve(args.result_dir) / mode / run
    out.mkdir(parents=True, exist_ok=False)
    return out


CSV_FIELDS = ["image", "weather_pred", "boxes", "classes",
              "restore_ms", "detect_ms", "total_ms", "result_image"]


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as f:   # 엑셀에서 한글 안 깨지게 utf-8-sig
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


# ---------------------------------------------------------------- 공통 실행 흐름
def run(mode, step):
    """mode: "serial" 또는 "parallel"
    step(image_path, ctx) -> (결과 이미지 BGR, YOLO Results, 복원 BGR, 날씨 번호, restore_ms, detect_ms, total_ms)
    """
    args = parse_args(mode)
    device = pick_device(args.device)
    images = list_images(args.input, args.limit)
    out = make_result_dir(args, mode)

    unet, num_classes = load_unet(args, device)
    yolo = load_yolo(args)
    weathers = load_weather_names(args.data_yaml, num_classes)
    ctx = {"args": args, "device": device, "unet": unet, "yolo": yolo}

    print(f"[{mode}] device={device} | images={len(images)} | yolo classes={yolo.names}")
    print(f"[{mode}] U-Net: {'random (흐름 확인용)' if args.unet_random else resolve(args.unet)}")
    print(f"[{mode}] 결과 폴더: {out}")

    rows = []
    for i, path in enumerate(images, 1):
        result_img, result, restored, weather_id, t_res, t_det, t_total = step(path, ctx)
        n_boxes, classes = box_summary(result, yolo.names)

        save_path = out / "images" / f"{path.stem}_{mode}.jpg"
        write_jpg(save_path, result_img)
        if not args.no_compare:
            original = read_bgr(path)
            weather = weathers[weather_id] if weather_id is not None and weather_id < len(weathers) else "-"
            panels = [(original, "original"),
                      (restored, f"restored (U-Net) | weather: {weather}"),
                      (result_img, f"{mode}: boxes {n_boxes}")]
            write_jpg(out / "compare" / f"{path.stem}_compare.jpg", compare_image(panels))

        rows.append({
            "image": str(path), "weather_pred": weathers[weather_id] if weather_id is not None else "",
            "boxes": n_boxes, "classes": classes,
            "restore_ms": round(t_res, 1), "detect_ms": round(t_det, 1), "total_ms": round(t_total, 1),
            "result_image": str(save_path.relative_to(out)),
        })
        print(f"  [{i}/{len(images)}] {path.name}: boxes {n_boxes} ({classes or '-'}) "
              f"| restore {t_res:.0f}ms detect {t_det:.0f}ms total {t_total:.0f}ms")

    write_csv(out / "results.csv", rows)
    avg = sum(r["total_ms"] for r in rows) / len(rows)
    print(f"[{mode}] 완료: {len(rows)}장, 평균 {avg:.0f}ms/장 -> {out / 'results.csv'}")
    return out
