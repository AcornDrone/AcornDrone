import sys
from pathlib import Path

if not __package__ or __package__ in ("train", "test"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ai.args.args_yolo import parse_args
from ai.train.train_yolo import main as train_main


MOUNT = Path("/content/drive")
PROJECT = MOUNT / "MyDrive" / "TeamDetection"


def parse_colab_args(parser):
    parser.add_argument("--dataset_root", type=Path, default=PROJECT / "dataset",
                        help="상대 data_dir 경로의 기준 폴더")
    # Colab에서는 dataset_root 아래의 total을 기본으로 사용한다.
    args = parse_args(parser, default_data_dir=Path("total"))
    if not MOUNT.is_mount() or not (MOUNT / "MyDrive").is_dir():
        parser.error("Google Drive를 /content/drive에 마운트하세요.")

    args.save_path = PROJECT / args.save_path
    args.result_dir = PROJECT / args.result_dir
    if args.data_dir is not None:
        args.data_dir = PROJECT / args.dataset_root / args.data_dir
    for key in ("checkpoint", "resume", "pretrained"):
        path = getattr(args, key, None)
        if path:
            setattr(args, key, args.save_path / path)
    return args


def main():
    return train_main(parse_colab_args)


if __name__ == "__main__":
    main()
