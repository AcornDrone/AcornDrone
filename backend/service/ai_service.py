
import cv2
import time
import numpy as np

from PIL import Image
from pathlib import Path

import torch
from torchvision.transforms.functional import to_pil_image, to_tensor

from ai.models.pipeline import load_pipeline
from ai.test.test_pipeline import draw_boxes, find_images

from dao.ai_dao import AiDAO
from core.database import DBConnection
import oracledb


BASE_DIR = Path(__file__).resolve().parents[2] # C:\AI_CAMP_20260921\my_github\drone\jihoon\AcornDrone

UNET_DIR = BASE_DIR / "ai/results/unet/deep_total_alpha05_1227/train/weights/unet_best.pth"
YOLO_DIR = BASE_DIR / "ai/results/yolo/yolo_total_1227/train/weights/yolo_best.pth"
DATA_DIR = BASE_DIR / "ai/dataset/total_x5/total/test"
# DATA_DIR = BASE_DIR / "ai/test_imgs"
SAVE_DIR = BASE_DIR / "ai/results/web"
IMAGE_DIR = BASE_DIR / "backend/images"
model = None
device = None

# AI-01
def initialize_model():
    global model, device
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    model = load_pipeline(UNET_DIR, YOLO_DIR, device, mode="serial")
    return model, device


def release_model():
    global model, device
    
    model = None
    device = None
    
# AI-02
def run_pipeline(image_path, model, device):
    
    if model is None or device is None:
        raise RuntimeError("AI 모델이 초기화되지 않았습니다.")
    
    with Image.open(image_path) as img:
        original = img.convert("RGB")
        original.thumbnail((640, 640))
        input_image = to_tensor(original).unsqueeze(0).to(device)
        
    
    output = model.predict(input_image)
    
        
    return {"original": original, 
            "restored": to_pil_image(output["restored"][0].clamp(0,1).cpu()),
            "weather": output["weather"],
            "boxes": output["boxes"]}
        
        
def show_image(result):
    # PIL(RGB) → cv2(BGR)
    original = cv2.cvtColor(np.array(result["original"]), cv2.COLOR_RGB2BGR)
    detected = cv2.cvtColor(np.array(result["restored"]), cv2.COLOR_RGB2BGR)

    for box in result["boxes"]:
        x1, y1, x2, y2 = map(int, box["bbox"])
        text = f"{box['class']} {box['confidence']:.2f}"
        cv2.rectangle(detected, (x1, y1), (x2, y2), (0, 0, 255), 2)
        cv2.putText(detected, text, (x1, max(y1 - 5, 15)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)

    cv2.imshow("input | detected", cv2.hconcat([original, detected]))
    cv2.waitKey(0)
    cv2.destroyAllWindows()

# AI-03
def save_images(orig_id, results):
    detected = draw_boxes(results["restored"], results["boxes"])
    images = {"orig": results["original"], "clean": results["restored"], "detected": detected}
    
    paths = {}
    for folder, image in images.items():
        (IMAGE_DIR / folder).mkdir(parents=True, exist_ok=True)
        image.save(IMAGE_DIR/ folder / f"{orig_id}.jpg", quality=95)
        paths[folder] = f"/images/{folder}/{orig_id}.jpg"
    return paths


def test_folder(image_path, model, device):
    image_paths = find_images(image_path)
    if not image_paths:
        raise FileNotFoundError(f"No images: {image_path}")
    
    for folder in ("restored", "detect"):
        (SAVE_DIR / folder).mkdir(parents=True, exist_ok=True)
        
    for number, path in enumerate(image_paths, start=1):
        with Image.open(path) as img:
            original = img.convert("RGB")
        original.thumbnail((640,640))    
        input_image = to_tensor(original).unsqueeze(0).to(device)
        
        start = time.perf_counter()
        output = model.predict(input_image)
        ms = (time.perf_counter() - start) * 1000
        print(round(ms, 1))
        
        name = f"{path.stem}.jpg"
        restored = to_pil_image(output["restored"][0].cpu())
        restored.save(SAVE_DIR / "restored" / name, quality=95)
        draw_boxes(restored, output["boxes"]).save(SAVE_DIR / "detect" / name, quality=95)
        
# AI-07
def run_model(orig_id, image_path, model, device, area_id):
    
    results = run_pipeline(image_path, model, device)
    paths = save_images(orig_id, results)
    #날씨 이름을 번호로 바꾸기
    weather_label = {"clean": 0, "dark": 1, "dust": 2, "fog": 3, "rain": 4}
    weather_id = weather_label[results["weather"]]
    try:
        with DBConnection.get_connection() as conn:
            AiDAO.delete_image(conn, orig_id)
            AiDAO.insert_image(conn, orig_id, area_id, paths["orig"], paths["clean"], paths["detected"])
            for box in results["boxes"]:
                AiDAO.insert_detection(conn, orig_id, weather_id, box)

        
            conn.commit()
    except oracledb.Error as exc:
        raise RuntimeError(f"DB 처리에 실패했습니다: {exc}") from exc



if __name__ == "__main__":
    
    print(f"BASE_DIR: {BASE_DIR}")
    print(f"U-NET_DIR: {UNET_DIR}")
    print(f"YOLO_DIR: {YOLO_DIR}")
    
    model, device = initialize_model()
    print(f"model: {model}")
    print(f"device: {device}")
    
    
    # image_path = DATA_DIR / "clean/images/image_s3r2_kiit_19_clean.jpeg"
    # # input_image, detected_image = run_pipeline(DATA_DIR, model, device)
    # result = run_pipeline(image_path, model, device)
    
    # test_folder(DATA_DIR, model, device)
    
    # drawn = draw_boxes(result["original"], result["boxes"])
    
    image_path = DATA_DIR / "fog/images/image_s3r2_kiit_1006_fog.jpeg"
    # result = run_pipeline(image_path, model, device)
    # paths = save_images("orig000001", result)
    
    # print(result["weather"], len(result["boxes"]))
    # print(paths)
    
    run_model("orig000001", image_path, model, device, area_id=5)

   
    print("저장 완료")