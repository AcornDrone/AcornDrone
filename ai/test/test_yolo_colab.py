import sys
from pathlib import Path

if not __package__ or __package__ in ("train", "test"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ai.train.train_yolo_colab import parse_colab_args
from ai.test.test_yolo import main as evaluate_main


def main():
    return evaluate_main(parse_colab_args)


if __name__ == "__main__":
    main()
