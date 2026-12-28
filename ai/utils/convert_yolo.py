"""ultralytics로 학습한 yolo_best.pt를 직접 만든 YOLO(ai/models/yolo.py)용 yolo_best.pth로 바꾼다.

ultralytics는 .pt를 읽는 이 파일에서만 필요하고, 만들어진 .pth는 ultralytics 없이 읽을 수 있다.
"""
import sys
from pathlib import Path

import torch

if not __package__ or __package__ == "utils":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ai.args.args_yolo import main_args, parse_args
from ai.models.yolo import PRETRAINED_LAYERS, build_yolo

# python ai/utils/convert_yolo.py --run_name yolo_kiit_1227
# python ai/utils/convert_yolo.py -p yolo_best.pt


def manage_path(args):
    # Start in root
    root = Path(__file__).resolve().parents[1]
    if args.colab:
        root = Path("/content/drive/MyDrive/TeamDetection")
        if not root.is_dir():
            raise FileNotFoundError(f"Please mount Google Drive: {root}")

    # Weights
    if args.pretrained:
        pt_path = root / args.pretrained
    elif args.run_name:
        pt_path = root / args.save_path / args.run_name / "train" / "weights" / "yolo_best.pt"
    else:
        raise ValueError("--run_name 또는 -p 가중치 경로를 입력하세요.")

    if not pt_path.is_file():
        raise FileNotFoundError(f"Check Path: {pt_path}")

    # Results: .pt와 같은 폴더, 같은 이름
    return pt_path, pt_path.with_suffix(".pth")


def rename_weights(official_weights):
    """가중치 값은 그대로 두고 이름만 바꾼다. 예) model.0.conv.weight -> conv1.conv.weight"""
    weights = {}
    for key, value in official_weights.items():
        _, index, name = key.split(".", 2)
        if name.startswith("one2one"):      # NMS 없이 쓰는 두 번째 head. 직접 만든 YOLO에는 없다.
            continue
        weights[f"{PRETRAINED_LAYERS[int(index)]}.{name}"] = value
    return weights


def main():
    #==================================
    # 1. Arguments & Path
    #==================================
    args = parse_args(main_args("test"))
    pt_path, pth_path = manage_path(args)

    #==================================
    # 2. Load ultralytics model (.pt)
    #==================================
    checkpoint = torch.load(pt_path, map_location="cpu", weights_only=False)
    official = (checkpoint.get("ema") or checkpoint["model"]).float()   # 학습이 끝나기 전에는 ema에 들어 있다.
    scale = official.yaml["scale"]          # n 또는 s
    names = official.names                  # {0: "Artilary", 1: "Missile", ...}

    #==================================
    # 3. Convert
    #==================================
    model = build_yolo(num_classes=len(names), scale=scale)
    # strict=True: 빠지거나 남는 가중치가 하나라도 있으면 오류로 멈춘다.
    model.load_state_dict(rename_weights(official.state_dict()), strict=True)

    #==================================
    # 4. Save (.pth)
    #==================================
    torch.save({
        "model_name" : f"yolo26{scale}",
        "scale"      : scale,
        "num_classes": len(names),
        "names"      : names,
        "model"      : model.state_dict(),
    }, pth_path)
    print(f"yolo26{scale} | classes: {len(names)} | weights: {len(model.state_dict())}")
    print(f"Saved: {pth_path}")


if __name__ == "__main__":
    main()
