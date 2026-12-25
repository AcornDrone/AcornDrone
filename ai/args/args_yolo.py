import argparse
from pathlib import Path


DEFAULT_DATA_DIR = Path("dataset/total")


def main_args(mode="train"):
    parser = argparse.ArgumentParser(description=f"YOLO object detection - {mode}")
    parser.add_argument("--run_name", type=str, default=None, help="실험 이름")
    parser.add_argument("--data_dir", type=Path, default=None,
                        help="data.yaml이 있는 폴더 또는 YAML 파일 경로 (기본 dataset/total)")
    parser.add_argument("--save_path", type=Path, default=Path("checkpoints"))
    parser.add_argument("--result_dir", type=Path, default=Path("results"))
    parser.add_argument("--device", default=None, help="cpu, 0 등 (기본 자동 선택)")
    
    # 노트북 관련 성능
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("-b", "--batch_size", type=int, default=4)
    parser.add_argument("--imgsz", type=int, default=640)

    if mode == "train":
        weights = parser.add_mutually_exclusive_group()
        #-p yolo26n -p yolo26s
        weights.add_argument("-p", "--pretrained", help="초기 가중치 경로 (기본 yolo26n.pt)") 
        weights.add_argument("--resume", type=Path, help="학습 재개용 yolo_check.pt")
        parser.add_argument("--seed", type=int, default=42)
        parser.add_argument("--epochs", type=int, default=1)
        parser.add_argument("--lr", type=float, default=None, help="지정 시 AdamW 초기 학습률")
    else:
        parser.add_argument("--checkpoint", type=Path, required=True)
        parser.add_argument("--split", choices=["val", "test"], default="test")
        parser.add_argument("--conf", type=float, default=0.001)
        parser.add_argument("--iou", type=float, default=0.7)
    return parser


def parse_args(parser, default_data_dir=DEFAULT_DATA_DIR):
    args = parser.parse_args()
    if args.data_dir is None and not getattr(args, "resume", None):
        args.data_dir = default_data_dir
    if args.batch_size < 1 or args.imgsz < 1 or args.workers < 0:
        parser.error("batch_size, imgsz는 양수, workers는 0 이상이어야 합니다.")
    if getattr(args, "epochs", 1) < 1 or getattr(args, "lr", None) is not None and args.lr <= 0:
        parser.error("epochs와 lr은 양수여야 합니다.")
    if hasattr(args, "conf") and not (0 <= args.conf <= 1 and 0 <= args.iou <= 1):
        parser.error("conf와 iou는 0~1 범위여야 합니다.")
    if args.run_name is not None:
        if args.run_name in ("", ".", "..") or any(c in args.run_name for c in "/\\:"):
            parser.error("run_name에는 폴더 이름만 입력하세요.")
    return args
