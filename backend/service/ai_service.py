
import cv2
import time
import numpy as np

from PIL import Image
from pathlib import Path

import torch
from torchvision.transforms.functional import to_pil_image, to_tensor

from ai.models.pipeline import load_pipeline
from ai.test.test_pipeline import draw_boxes, find_images



BASE_DIR = Path(__file__).resolve().parents[2] # C:\AI_CAMP_20260921\my_github\drone\jihoon\AcornDrone

UNET_DIR = BASE_DIR / "ai/results/unet/deep_total_alpha05_1227/train/weights/unet_best.pth"
YOLO_DIR = BASE_DIR / "ai/results/yolo/yolo_total_1227/train/weights/yolo_best.pth"
DATA_DIR = BASE_DIR / "ai/dataset/total_x5/total/test"
# DATA_DIR = BASE_DIR / "ai/test_imgs"
SAVE_DIR = BASE_DIR / "ai/results/web"
model = None
device = None


def initialize_model():
    global model, device
    from ai.test.test_unet import load_model

    model, device = load_model(MODEL_DIR)


def restore(image_path):
    if model is None or device is None:
        raise RuntimeError("AI 모델이 초기화되지 않았습니다.")
    from ai.test.test_unet import restore_img

    return restore_img(image_path, model, device)


def release_model():
    global model, device

    model = None
    device = None


def restore_pil(image_path):
    from torchvision.transforms.functional import to_pil_image

    restored_img, weather_label = restore(image_path)

    restored_img = restored_img.squeeze(0).detach().cpu()
    restored_img = restored_img.clamp(0, 1)
    restored_img = to_pil_image(restored_img)

    return restored_img, weather_label
