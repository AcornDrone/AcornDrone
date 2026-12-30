from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
MODEL_DIR = BASE_DIR / "ai" / "unet_best.pth"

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