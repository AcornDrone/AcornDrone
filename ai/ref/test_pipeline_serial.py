"""U-Net + YOLO 직렬 연결 테스트

흐름: 원본 -> U-Net 복원 -> 복원본으로 YOLO 탐지 -> 복원본 위에 박스

YOLO 가 직접 본 이미지(복원본) 위에 박스를 그리므로 result.plot() 만으로 박스가 나온다.

실행 (AcornDrone 폴더에서)
    python -m ai.test.test_pipeline_serial --unet [U-Net 체크포인트] --input [이미지 폴더] --limit 3
    python -m ai.test.test_pipeline_serial --unet_random --input [이미지 폴더] --limit 3   # 가중치 없이 흐름만 확인
"""
import sys
import time
from pathlib import Path

if not __package__ or __package__ in ("train", "test"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ai.utils.pipeline_common import detect, restore, run, sync


def serial_step(image_path, ctx):
    device = ctx["device"]
    start = time.perf_counter()

    # 1. U-Net 복원
    restored, weather_id, t_restore = restore(ctx["unet"], device, image_path)
    # 2. 복원본으로 YOLO 탐지 (앞 단계가 끝나야 시작 = 직렬)
    result, t_detect = detect(ctx["yolo"], restored, ctx["args"], device)

    sync(device)
    t_total = (time.perf_counter() - start) * 1000
    # 3. YOLO 가 본 이미지(복원본) 위에 박스 그리기
    return result.plot(), result, restored, weather_id, t_restore, t_detect, t_total


if __name__ == "__main__":
    run("serial", serial_step)
