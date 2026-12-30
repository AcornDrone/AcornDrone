"""U-Net + YOLO 직렬 평가 (mAP)

흐름: total 의 test 이미지 -> U-Net 복원 -> 복원 이미지 + 원래 라벨로 YOLO 평가(mAP)
     날씨(clean, dark, dust, fog, rain)별 결과와 전체 결과를 함께 저장한다.

--no_restore 를 붙이면 복원 없이 원본(날씨 이미지)으로 같은 방식의 평가를 한다.
(예: total 로 학습한 YOLO 를 같은 기준으로 날씨별 비교할 때)

실행 (AcornDrone 폴더에서)
    python -m ai.test.test_pipeline_serial_eval --unet [U-Net 체크포인트] --yolo [YOLO 체크포인트]
    python -m ai.test.test_pipeline_serial_eval --no_restore --yolo [YOLO 체크포인트]
결과: results/serial_eval/[run_name]/ 에 metrics.json, summary.csv, restored/(복원 이미지·라벨)
"""
import argparse
import csv
import json
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

if not __package__ or __package__ in ("train", "test"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import cv2
import yaml

AI_ROOT = Path(__file__).resolve().parents[1]
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


# ---------------------------------------------------------------- 인자
def main_args():
    parser = argparse.ArgumentParser(description="U-Net + YOLO serial evaluation (mAP)")
    parser.add_argument("--unet", type=Path, default=None, help="U-Net 체크포인트 (.pth)")
    parser.add_argument("--no_restore", action="store_true", help="복원 없이 원본으로 평가")
    parser.add_argument("--yolo", type=Path, required=True, help="YOLO 체크포인트 (yolo_best.pt)")
    parser.add_argument("--data_dir", type=Path, default=Path("dataset/total"),
                        help="data.yaml 이 있는 total 폴더")
    parser.add_argument("--split", choices=["valid", "test"], default="test")
    parser.add_argument("--result_dir", type=Path, default=Path("results"))
    parser.add_argument("--run_name", type=str, default=None)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("-b", "--batch_size", type=int, default=16)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--conf", type=float, default=0.001, help="test_yolo 와 같은 기본값")
    parser.add_argument("--iou", type=float, default=0.7, help="test_yolo 와 같은 기본값")
    parser.add_argument("--device", default=None, help="cpu, 0 등 (기본 자동)")
    return parser


def check_args(parser, args):
    if not args.no_restore and args.unet is None:
        parser.error("--unet 을 주거나, 복원 없이 평가하려면 --no_restore 를 붙이세요.")
    if args.no_restore and args.unet is not None:
        parser.error("--unet 과 --no_restore 는 함께 쓸 수 없습니다.")
    return args


def parse_args(parser):
    """로컬: 상대 경로는 ai 폴더 기준"""
    args = check_args(parser, parser.parse_args())
    for key in ("unet", "yolo", "data_dir", "result_dir"):
        value = getattr(args, key)
        if value is not None and not value.is_absolute():
            setattr(args, key, AI_ROOT / value)
    return args


# ---------------------------------------------------------------- 데이터
def read_data_yaml(data_dir):
    path = data_dir / "data.yaml"
    if not path.is_file():
        raise FileNotFoundError(path)
    with path.open(encoding="utf-8-sig") as f:
        config = yaml.safe_load(f)
    weathers = config.get("weather_names") or {0: "clean", 1: "dark", 2: "dust", 3: "fog", 4: "rain"}
    weathers = [weathers[i] for i in sorted(weathers)] if isinstance(weathers, dict) else list(weathers)
    return config["names"], config["nc"], weathers


def list_images(folder):
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in IMAGE_EXTS)


def write_png(path, image):
    """한글 경로도 저장할 수 있게 imencode + tofile 사용. 복원 결과는 손실 없이 png 로 저장"""
    ok, buf = cv2.imencode(".png", image)
    if not ok:
        raise ValueError(f"저장 실패: {path}")
    buf.tofile(str(path))


def build_restored_set(args, weathers, out):
    """split 의 날씨별 이미지를 U-Net 으로 복원해서 YOLO 폴더 구조(images/labels)로 저장"""
    from ai.utils.pipeline_common import load_unet, pick_device, restore

    device = pick_device("auto" if args.device is None else
                         (f"cuda:{args.device}" if str(args.device).isdigit() else args.device))
    unet_args = argparse.Namespace(unet=str(args.unet), unet_random=False)
    unet, _ = load_unet(unet_args, device)

    root = out / "restored"
    timing = {}
    for weather in weathers:
        src = args.data_dir / args.split / weather
        images = list_images(src / "images")
        dst_img = root / args.split / weather / "images"
        dst_lbl = root / args.split / weather / "labels"
        dst_img.mkdir(parents=True, exist_ok=True)
        dst_lbl.mkdir(parents=True, exist_ok=True)

        total_ms = 0.0
        for path in images:
            restored, _, ms = restore(unet, device, path)
            total_ms += ms
            write_png(dst_img / f"{path.stem}.png", restored)
            label = src / "labels" / f"{path.stem}.txt"
            if label.is_file():
                shutil.copyfile(label, dst_lbl / label.name)
        timing[weather] = {"images": len(images), "restore_ms_per_image": total_ms / max(len(images), 1)}
        print(f"  복원 {weather}: {len(images)}장, 평균 {timing[weather]['restore_ms_per_image']:.1f}ms/장")
    return root, timing


def write_eval_yaml(path, root, split, folders, names, nc):
    config = {"path": str(root), "train": folders[0], "val": list(folders), split: list(folders),
              "nc": nc, "names": names}
    with path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(config, f, allow_unicode=True, sort_keys=False)
    return path


# ---------------------------------------------------------------- 평가
def evaluate(yolo, yaml_path, args, out, name):
    metrics = yolo.val(data=str(yaml_path), split=args.split if args.split == "test" else "val",
                       project=str(out / "val"), name=name, exist_ok=True,
                       batch=args.batch_size, imgsz=args.imgsz, workers=args.workers,
                       device=args.device, conf=args.conf, iou=args.iou, plots=True, verbose=False)
    return {"precision": float(metrics.box.mp), "recall": float(metrics.box.mr),
            "map50": float(metrics.box.map50), "map50_95": float(metrics.box.map),
            "speed_ms_per_image": {k: float(v) for k, v in metrics.speed.items()}}


def main(parse=parse_args):
    parser = main_args()
    args = parse(parser)
    if not args.yolo.is_file():
        raise FileNotFoundError(args.yolo)
    if args.unet is not None and not args.unet.is_file():
        raise FileNotFoundError(args.unet)

    mode = "raw" if args.no_restore else "serial"
    run = args.run_name or datetime.now().strftime(f"{mode}_%Y%m%d_%H%M%S")
    out = args.result_dir / "serial_eval" / run
    out.mkdir(parents=True, exist_ok=False)

    names, nc, weathers = read_data_yaml(args.data_dir)
    print(f"[{mode}] data={args.data_dir} split={args.split} weathers={weathers}")
    print(f"[{mode}] U-Net={args.unet or '-'} | YOLO={args.yolo}")
    print(f"[{mode}] 결과 폴더: {out}")

    # 1. 평가할 이미지 준비 (serial: U-Net 복원 / raw: 원본 그대로)
    start = time.perf_counter()
    if args.no_restore:
        root, timing = args.data_dir, {}
    else:
        root, timing = build_restored_set(args, weathers, out)
    restore_sec = time.perf_counter() - start

    # 2. 날씨별 + 전체 YAML
    yaml_dir = out / "yaml"
    yaml_dir.mkdir()
    targets = {w: [f"{args.split}/{w}/images"] for w in weathers}
    targets["all"] = [f"{args.split}/{w}/images" for w in weathers]

    # 3. YOLO 평가
    from ultralytics import YOLO
    from ai.utils.visualize import save_plot_png
    yolo = YOLO(str(args.yolo))
    yolo.add_callback("on_plot_figure", save_plot_png)
    results = {}
    for name, folders in targets.items():
        yaml_path = write_eval_yaml(yaml_dir / f"{name}.yaml", root, args.split, folders, names, nc)
        results[name] = evaluate(yolo, yaml_path, args, out, name)
        r = results[name]
        print(f"  {name:6s} mAP50 {r['map50']:.4f} | mAP50-95 {r['map50_95']:.4f} | P {r['precision']:.4f} | R {r['recall']:.4f}")

    # 4. 저장
    report = {"mode": mode, "unet": str(args.unet) if args.unet else None, "yolo": str(args.yolo),
              "data": str(args.data_dir), "split": args.split, "imgsz": args.imgsz,
              "conf": args.conf, "iou": args.iou, "restore_seconds": round(restore_sec, 1),
              "restore_timing": timing, "results": results}
    with (out / "metrics.json").open("w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=4)
    with (out / "summary.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["weather", "map50", "map50_95", "precision", "recall"])
        for name, r in results.items():
            writer.writerow([name, f"{r['map50']:.4f}", f"{r['map50_95']:.4f}",
                             f"{r['precision']:.4f}", f"{r['recall']:.4f}"])
    print(f"[{mode}] 완료 -> {out / 'metrics.json'}")
    return report


if __name__ == "__main__":
    main()
