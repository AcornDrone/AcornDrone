"""사진 한 장 -> U-Net(복원, 날씨) + YOLO(물체 박스). ultralytics 없이 동작한다.

serial   : 사진 -> U-Net -> 복원 사진 -> YOLO
parallel : 사진 -> U-Net -> 복원 사진 (화면용)
           사진 -> YOLO
"""
import torch
import torch.nn as nn
import torch.nn.functional as F

from ai.models.unet import build_model
from ai.models.yolo import build_yolo, postprocess


# ================================================================
# YOLO 입력 크기 맞추기 / 박스 되돌리기
# ================================================================
def letterbox(image, size=640):
    """비율을 유지하며 긴 변을 size로 맞추고, 32의 배수가 되도록 가장자리를 회색으로 채운다."""
    h, w = image.shape[-2:]
    scale = min(size / h, size / w)
    new_h, new_w = round(h * scale), round(w * scale)
    image = F.interpolate(image, size=(new_h, new_w), mode="bilinear", align_corners=False)

    pad_h, pad_w = -new_h % 32, -new_w % 32
    top, left = pad_h // 2, pad_w // 2
    image = F.pad(image, (left, pad_w - left, top, pad_h - top), value=114 / 255)
    return image, scale, left, top


def restore_boxes(boxes, scale, left, top, h, w):
    """letterbox를 거꾸로 계산해 박스를 원래 사진의 좌표로 되돌린다."""
    boxes = boxes.clone()
    boxes[:, [0, 2]] = ((boxes[:, [0, 2]] - left) / scale).clamp(0, w)
    boxes[:, [1, 3]] = ((boxes[:, [1, 3]] - top) / scale).clamp(0, h)
    return boxes


# ================================================================
# Pipeline
# ================================================================
class Pipeline(nn.Module):
    def __init__(self, unet, yolo, weather_names, object_names, mode="serial"):
        super().__init__()
        self.unet = unet
        self.yolo = yolo
        self.weather_names = weather_names      # ["clean", "dark", ...]
        self.object_names = object_names        # {0: "Artilary", ...}
        self.mode = mode

    def restore(self, image):
        """복원 사진과 날씨 이름. test_unet.py의 restore_img와 같은 계산"""
        h, w = image.shape[-2:]
        x = F.pad(image, (0, -w % 16, 0, -h % 16), mode="replicate")
        restored, m = self.unet(x)

        weather = None
        if hasattr(self.unet, "classification_head"):
            weather = self.weather_names[self.unet.classification_head(m).argmax(dim=1).item()]
        return restored[..., :h, :w], weather

    def detect(self, image, imgsz, conf, iou):
        """박스 목록. bbox는 원래 사진의 x1, y1, x2, y2 (pixel)"""
        h, w = image.shape[-2:]
        x, scale, left, top = letterbox(image, imgsz)
        result = postprocess(self.yolo(x), conf, iou)[0]        # (N, 6) = x1, y1, x2, y2, score, class
        bboxes = restore_boxes(result[:, :4], scale, left, top, h, w)

        boxes = []
        for bbox, score, class_id in zip(bboxes.tolist(), result[:, 4].tolist(), result[:, 5].int().tolist()):
            boxes.append({
                "class_id"  : class_id,
                "class"     : self.object_names[class_id],
                "confidence": round(score, 4),
                "bbox"      : [round(v, 1) for v in bbox],
            })
        return boxes

    @torch.no_grad()
    def predict(self, image, imgsz=640, conf=0.25, iou=0.7):
        """image: (1, 3, H, W) RGB, 0~1"""
        restored, weather = self.restore(image)
        source = restored if self.mode == "serial" else image       # 직렬과 병렬의 차이는 이 한 줄
        boxes = self.detect(source, imgsz, conf, iou)
        return {"restored": restored, "weather": weather, "boxes": boxes}


# ================================================================
# Load Weights
# ================================================================
def load_pipeline(unet_path, yolo_path, device, mode="serial"):
    """unet_best.pth와 convert_yolo.py로 만든 yolo_best.pth를 읽어 하나로 묶는다."""
    unet_ckpt = torch.load(unet_path, map_location="cpu", weights_only=True)
    unet = build_model(unet_ckpt["model_name"], base=unet_ckpt["base"], num_classes=unet_ckpt["num_classes"])
    unet.load_state_dict(unet_ckpt["model"])

    yolo_ckpt = torch.load(yolo_path, map_location="cpu", weights_only=True)
    yolo = build_yolo(yolo_ckpt["num_classes"], yolo_ckpt["scale"])
    yolo.load_state_dict(yolo_ckpt["model"])

    pipeline = Pipeline(unet, yolo, unet_ckpt["weather_names"], yolo_ckpt["names"], mode)
    return pipeline.to(device).eval()
