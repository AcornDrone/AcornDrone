"""U-Net + YOLO 병렬 연결 테스트

흐름: 원본 -> YOLO 탐지
      원본 -> U-Net 복원        (두 작업을 동시에 실행)
      => 원본에서 찾은 박스를 복원본 위에 다시 그림

병렬에서 박스가 안 보였던 이유:
    YOLO 는 원본을 보고 박스를 만들고 result.plot() 도 원본 위에 그린다.
    복원본은 YOLO 를 거치지 않으므로 박스가 없다.
해결:
    result.plot(img=복원본) 으로 원본에서 찾은 박스를 복원본 위에 그린다.
    restore_img() 가 복원본을 원본과 같은 크기로 돌려주므로 박스 좌표를 그대로 쓸 수 있다.

실행 (AcornDrone 폴더에서)
    python -m ai.test.test_pipeline_parallel --unet [U-Net 체크포인트] --input [이미지 폴더] --limit 3
    python -m ai.test.test_pipeline_parallel --unet_random --input [이미지 폴더] --limit 3   # 가중치 없이 흐름만 확인
"""
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

if not __package__ or __package__ in ("train", "test"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ai.utils.pipeline_common import detect, restore, run, sync

_pool = ThreadPoolExecutor(max_workers=2)


def parallel_step(image_path, ctx):
    device = ctx["device"]
    start = time.perf_counter()

    # 1. 원본으로 YOLO 탐지와 U-Net 복원을 동시에 시작
    det_job = _pool.submit(detect, ctx["yolo"], str(image_path), ctx["args"], device)
    res_job = _pool.submit(restore, ctx["unet"], device, image_path)
    result, t_detect = det_job.result()
    restored, weather_id, t_restore = res_job.result()

    sync(device)
    t_total = (time.perf_counter() - start) * 1000

    # 2. 원본에서 찾은 박스를 복원본 위에 그리기
    if restored.shape[:2] != result.orig_shape:
        raise ValueError(f"복원본 크기 {restored.shape[:2]} 와 원본 크기 {result.orig_shape} 가 다릅니다.")
    return result.plot(img=restored), result, restored, weather_id, t_restore, t_detect, t_total


if __name__ == "__main__":
    run("parallel", parallel_step)
