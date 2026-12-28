import argparse


def main_args():
    parser = argparse.ArgumentParser(description="U-Net + YOLO pipeline")

    # Experiment name
    parser.add_argument("--run_name", type=str, default="pipeline_1", help="결과 폴더 이름")

    # Input: 폴더(하위 폴더 포함) 또는 사진 한 장
    parser.add_argument("--data_dir", type=str, default="test_imgs", help="예: dataset/total_x5/total/test")

    # Weights: 학습할 때 쓴 run_name
    parser.add_argument("--unet", type=str, default="deep_total_x5_1227", help="results/unet 안의 실험 이름")
    parser.add_argument("--yolo", type=str, default="yolo_kiit_1227", help="results/yolo 안의 실험 이름")

    # Pipeline
    parser.add_argument("--mode", choices=["serial", "parallel"], default="serial",
                        help="YOLO에 넣는 사진. serial: 복원 사진, parallel: 원본 사진")

    # Save_path
    parser.add_argument("--save_path", type=str, default="results/pipeline")

    # System setting
    parser.add_argument("--device", type=str, default=None, help="cpu, cuda (기본 자동 선택)")

    # Colab
    parser.add_argument("--colab", action="store_true", help="Colab에서 실행")

    # Detection
    parser.add_argument("--imgsz", type=int, default=640, help="YOLO에 넣는 사진 크기")
    parser.add_argument("--conf", type=float, default=0.25, help="이 점수보다 높은 박스만 사용")
    parser.add_argument("--iou", type=float, default=0.7, help="NMS 기준")

    return parser
