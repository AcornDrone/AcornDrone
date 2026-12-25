"""U-Net + YOLO 직렬 평가 (Colab)

경로 기준 (train_yolo_colab.py 와 같은 규칙)
    --unet, --yolo : MyDrive/TeamDetection/checkpoints 기준 상대 경로 또는 절대 경로
    --data_dir     : MyDrive/TeamDetection/dataset 기준 (기본 total)
    --result_dir   : MyDrive/TeamDetection 기준 (기본 results)

실행 (/content/AcornDrone 에서)
    python -m ai.test.test_pipeline_serial_eval_colab --unet [U-Net run]/unet_best.pth --yolo yolo_original/weights/yolo_best.pt
    python -m ai.test.test_pipeline_serial_eval_colab --no_restore --yolo yolo_weather/weights/yolo_best.pt
"""
import sys
from pathlib import Path

if not __package__ or __package__ in ("train", "test"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ai.test.test_pipeline_serial_eval import check_args, main as eval_main

MOUNT = Path("/content/drive")
PROJECT = MOUNT / "MyDrive" / "TeamDetection"


def parse_colab_args(parser):
    parser.set_defaults(data_dir=Path("total"))
    args = check_args(parser, parser.parse_args())
    if not MOUNT.is_mount() or not (MOUNT / "MyDrive").is_dir():
        parser.error("Google Drive를 /content/drive에 마운트하세요. (WSL: colab drivemount -s drone)")

    checkpoints = PROJECT / "checkpoints"
    args.result_dir = PROJECT / args.result_dir       # 절대 경로면 그대로
    args.data_dir = PROJECT / "dataset" / args.data_dir
    args.yolo = checkpoints / args.yolo
    if args.unet is not None:
        args.unet = checkpoints / args.unet
    return args


def main():
    return eval_main(parse_colab_args)


if __name__ == "__main__":
    main()
