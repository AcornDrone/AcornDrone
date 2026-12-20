
from pathlib import Path
from ai.evaluate import load_model, restore_img


BASE_DIR = Path(__file__).resolve().parent.parent.parent
MODEL_DIR = BASE_DIR / "ai" / "model_best.pth"

model = None
device = None

def initialize_model():
    global model, device
    
    model, device = load_model(MODEL_DIR)
    
def restore(image_path):
    if model is None or device is None:
        raise RuntimeError("AI 모델이 초기화되지 않았습니다.")
    return restore_img(image_path, model, device)

def release_model():
    global model, device
    
    model = None
    device = None