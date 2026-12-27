"""PyTorch로 직접 구현한 YOLO26 (n, s).

입력 : (B, 3, H, W) RGB, 0~1, H와 W는 32의 배수. U-Net의 복원 이미지를 그대로 넣을 수 있다.
출력 : dict
    boxes   (B, N, 4)   x1, y1, x2, y2 (pixel)
    scores  (B, N, C)   클래스별 logit (sigmoid 적용 전)
    anchors (N, 2)      예측 위치의 중심 (pixel)
    strides (N, 1)      예측 위치의 stride (8, 16, 32)
"""
import math
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision.ops import batched_nms

WEIGHTS_URL = "https://github.com/ultralytics/assets/releases/download/v8.4.0/{}"


# ================================================================
# Blocks
# ================================================================
class Conv(nn.Module):
    """Conv2d + BatchNorm + SiLU"""
    def __init__(self, in_ch, out_ch, kernel=1, stride=1, groups=1, act=True):
        super().__init__()
        self.conv = nn.Conv2d(in_ch, out_ch, kernel, stride, kernel // 2, groups=groups, bias=False)
        self.bn = nn.BatchNorm2d(out_ch, eps=1e-3, momentum=0.03)
        self.act = nn.SiLU() if act else nn.Identity()

    def forward(self, x):
        return self.act(self.bn(self.conv(x)))


class Bottleneck(nn.Module):
    """3x3 Conv 두 개와 skip connection"""
    def __init__(self, ch, expansion=0.5):
        super().__init__()
        hidden = int(ch * expansion)
        self.cv1 = Conv(ch, hidden, 3)
        self.cv2 = Conv(hidden, ch, 3)

    def forward(self, x):
        return x + self.cv2(self.cv1(x))


class C3k(nn.Module):
    """입력을 두 갈래로 나눠 한쪽만 Bottleneck에 통과시킨다."""
    def __init__(self, ch):
        super().__init__()
        hidden = ch // 2
        self.cv1 = Conv(ch, hidden)
        self.cv2 = Conv(ch, hidden)
        self.cv3 = Conv(2 * hidden, ch)
        self.m = nn.Sequential(Bottleneck(hidden, 1.0), Bottleneck(hidden, 1.0))

    def forward(self, x):
        return self.cv3(torch.cat([self.m(self.cv1(x)), self.cv2(x)], dim=1))


class Attention(nn.Module):
    """특징맵의 모든 위치 사이의 multi-head self-attention"""
    def __init__(self, ch, heads):
        super().__init__()
        self.heads = heads
        self.head_dim = ch // heads
        self.key_dim = self.head_dim // 2
        self.qkv = Conv(ch, ch + 2 * self.key_dim * heads, act=False)
        self.proj = Conv(ch, ch, act=False)
        self.pe = Conv(ch, ch, 3, groups=ch, act=False)     # 위치 정보

    def forward(self, x):
        b, c, h, w = x.shape
        qkv = self.qkv(x).view(b, self.heads, 2 * self.key_dim + self.head_dim, h * w)
        q, k, v = qkv.split([self.key_dim, self.key_dim, self.head_dim], dim=2)

        attention = (q.transpose(-2, -1) @ k) * self.key_dim ** -0.5
        attention = attention.softmax(dim=-1)
        out = (v @ attention.transpose(-2, -1)).reshape(b, c, h, w)
        return self.proj(out + self.pe(v.reshape(b, c, h, w)))


class PSABlock(nn.Module):
    """Attention + Feed Forward"""
    def __init__(self, ch):
        super().__init__()
        self.attn = Attention(ch, heads=max(ch // 64, 1))
        self.ffn = nn.Sequential(Conv(ch, 2 * ch), Conv(2 * ch, ch, act=False))

    def forward(self, x):
        x = x + self.attn(x)
        return x + self.ffn(x)


class C3k2(nn.Module):
    """YOLO26의 기본 특징 추출 블록. block 종류에 따라 안쪽 구조가 달라진다."""
    def __init__(self, in_ch, out_ch, block, expansion=0.5):
        super().__init__()
        hidden = int(out_ch * expansion)
        self.cv1 = Conv(in_ch, 2 * hidden)
        self.cv2 = Conv(3 * hidden, out_ch)
        blocks = {
            "bottleneck": lambda: Bottleneck(hidden),
            "c3k"       : lambda: C3k(hidden),
            "attention" : lambda: nn.Sequential(Bottleneck(hidden), PSABlock(hidden)),
        }
        self.m = nn.ModuleList([blocks[block]()])

    def forward(self, x):
        a, b = self.cv1(x).chunk(2, dim=1)
        return self.cv2(torch.cat([a, b, self.m[0](b)], dim=1))


class SPPF(nn.Module):
    """MaxPool을 반복해 여러 크기의 수용 영역을 합친다."""
    def __init__(self, ch):
        super().__init__()
        self.cv1 = Conv(ch, ch // 2, act=False)
        self.cv2 = Conv(ch * 2, ch)
        self.m = nn.MaxPool2d(5, stride=1, padding=2)

    def forward(self, x):
        features = [self.cv1(x)]
        for _ in range(3):
            features.append(self.m(features[-1]))
        return x + self.cv2(torch.cat(features, dim=1))


class C2PSA(nn.Module):
    """채널 절반에만 attention을 적용한다."""
    def __init__(self, ch):
        super().__init__()
        self.cv1 = Conv(ch, ch)
        self.cv2 = Conv(ch, ch)
        self.m = nn.Sequential(PSABlock(ch // 2))

    def forward(self, x):
        a, b = self.cv1(x).chunk(2, dim=1)
        return self.cv2(torch.cat([a, self.m(b)], dim=1))


class Detect(nn.Module):
    """크기가 다른 특징맵 3개에서 박스와 클래스를 예측한다."""
    strides = (8, 16, 32)

    def __init__(self, channels, num_classes):
        super().__init__()
        self.num_classes = num_classes
        box_ch = max(16, channels[0] // 4)
        cls_ch = max(channels[0], 80)       # COCO(80개 클래스) 가중치를 옮길 수 있도록 고정

        self.cv2 = nn.ModuleList(       # 박스: 중심에서 좌, 상, 우, 하까지의 거리
            nn.Sequential(Conv(ch, box_ch, 3), Conv(box_ch, box_ch, 3), nn.Conv2d(box_ch, 4, 1))
            for ch in channels)
        self.cv3 = nn.ModuleList(       # 클래스
            nn.Sequential(
                nn.Sequential(Conv(ch, ch, 3, groups=ch), Conv(ch, cls_ch)),
                nn.Sequential(Conv(cls_ch, cls_ch, 3, groups=cls_ch), Conv(cls_ch, cls_ch)),
                nn.Conv2d(cls_ch, num_classes, 1))
            for ch in channels)

        # 학습 초기에 모든 위치를 물체라고 예측하지 않도록 bias를 낮게 시작
        for stride, box, cls in zip(self.strides, self.cv2, self.cv3):
            nn.init.constant_(box[-1].bias, 2.0)
            nn.init.constant_(cls[-1].bias, math.log(5 / num_classes / (640 / stride) ** 2))

    def forward(self, features):
        distances, scores, anchors, strides = [], [], [], []
        for x, stride, box, cls in zip(features, self.strides, self.cv2, self.cv3):
            h, w = x.shape[-2:]
            distances.append(box(x).flatten(2).transpose(1, 2) * stride)
            scores.append(cls(x).flatten(2).transpose(1, 2))

            y, x_ = torch.meshgrid(torch.arange(h, device=x.device), torch.arange(w, device=x.device), indexing="ij")
            anchors.append((torch.stack([x_, y], dim=-1).view(-1, 2) + 0.5) * stride)
            strides.append(torch.full((h * w, 1), stride, device=x.device))

        # AMP를 쓰더라도 좌표와 loss는 float32로 계산
        distances = torch.cat(distances, dim=1).float()
        anchors = torch.cat(anchors).float()
        left_top, right_bottom = distances.chunk(2, dim=-1)
        return {
            "boxes"  : torch.cat([anchors - left_top, anchors + right_bottom], dim=-1),
            "scores" : torch.cat(scores, dim=1).float(),
            "anchors": anchors,
            "strides": torch.cat(strides).float(),
        }


# ================================================================
# Model
# ================================================================
class YOLO(nn.Module):
    widths = {"n": 0.25, "s": 0.50}

    def __init__(self, num_classes, scale="n"):
        super().__init__()
        c1, c2, c3, c4, c5 = [int(ch * self.widths[scale]) for ch in (64, 128, 256, 512, 1024)]

        # Backbone                                              # 640 입력 기준 출력 크기
        self.conv1  = Conv(3, c1, 3, 2)                         # 320
        self.conv2  = Conv(c1, c2, 3, 2)                        # 160
        self.block2 = C3k2(c2, c3, "bottleneck", 0.25)
        self.conv3  = Conv(c3, c3, 3, 2)                        # 80
        self.block3 = C3k2(c3, c4, "bottleneck", 0.25)
        self.conv4  = Conv(c4, c4, 3, 2)                        # 40
        self.block4 = C3k2(c4, c4, "c3k")
        self.conv5  = Conv(c4, c5, 3, 2)                        # 20
        self.block5 = C3k2(c5, c5, "c3k")
        self.sppf   = SPPF(c5)
        self.psa    = C2PSA(c5)

        # Neck: 깊은 특징을 위로 올려 합친 뒤 다시 아래로 내린다
        self.up4    = C3k2(c5 + c4, c4, "c3k")                  # 40
        self.up3    = C3k2(c4 + c4, c3, "c3k")                  # 80
        self.down4  = Conv(c3, c3, 3, 2)
        self.out4   = C3k2(c3 + c4, c4, "c3k")                  # 40
        self.down5  = Conv(c4, c4, 3, 2)
        self.out5   = C3k2(c4 + c5, c5, "attention")            # 20

        # Head
        self.detect = Detect((c3, c4, c5), num_classes)

    def forward(self, images):
        # Backbone
        x  = self.block2(self.conv2(self.conv1(images)))
        p3 = self.block3(self.conv3(x))
        p4 = self.block4(self.conv4(p3))
        p5 = self.psa(self.sppf(self.block5(self.conv5(p4))))

        # Neck
        up4  = self.up4(torch.cat([F.interpolate(p5, scale_factor=2), p4], dim=1))
        out3 = self.up3(torch.cat([F.interpolate(up4, scale_factor=2), p3], dim=1))
        out4 = self.out4(torch.cat([self.down4(out3), up4], dim=1))
        out5 = self.out5(torch.cat([self.down5(out4), p5], dim=1))

        # Head
        return self.detect([out3, out4, out5])


# COCO 가중치의 layer 번호 -> 위 모델의 layer 이름
PRETRAINED_LAYERS = {
    0: "conv1", 1: "conv2", 2: "block2", 3: "conv3", 4: "block3", 5: "conv4", 6: "block4", 7: "conv5",
    8: "block5", 9: "sppf", 10: "psa", 13: "up4", 16: "up3", 17: "down4", 19: "out4", 20: "down5",
    22: "out5", 23: "detect",
}


def build_yolo(num_classes, scale="n", weights=None):
    """weights: COCO 사전학습 yolo26n.pt / yolo26s.pt. None이면 처음부터 학습한다."""
    model = YOLO(num_classes, scale)
    if weights is not None:
        load_coco_weights(model, weights)
    return model


def load_coco_weights(model, path):
    """클래스 수가 달라 shape이 맞지 않는 층을 제외하고 COCO 가중치를 복사한다.

    공식 .pt는 모델 객체째로 저장되어 있어, 파일을 읽을 때만 ultralytics가 설치되어 있어야 한다.
    """
    path = Path(path)
    if not path.is_file():
        torch.hub.download_url_to_file(WEIGHTS_URL.format(path.name), str(path))
    pretrained = torch.load(path, map_location="cpu", weights_only=False)["model"].float().state_dict()

    current = model.state_dict()
    matched = {}
    for key, value in pretrained.items():
        _, index, name = key.split(".", 2)                  # model.0.conv.weight
        key = f"{PRETRAINED_LAYERS[int(index)]}.{name}"
        if key in current and current[key].shape == value.shape:
            matched[key] = value
    if len(matched) < 0.9 * len(current):
        raise ValueError(f"{path.name}이 모델 크기와 맞지 않습니다: {len(matched)}/{len(current)}")
    model.load_state_dict(matched, strict=False)
    print(f"COCO weights: {len(matched)}/{len(current)} loaded from {path.name}")


# ================================================================
# Loss
# ================================================================
def box_ciou(a, b, eps=1e-7):
    """CIoU = IoU - 중심 거리 - 가로세로 비율 차이. a와 b는 (..., 4) x1, y1, x2, y2"""
    ax1, ay1, ax2, ay2 = a.unbind(-1)
    bx1, by1, bx2, by2 = b.unbind(-1)
    aw, ah, bw, bh = ax2 - ax1, ay2 - ay1 + eps, bx2 - bx1, by2 - by1 + eps

    inter = (ax2.minimum(bx2) - ax1.maximum(bx1)).clamp(0) * (ay2.minimum(by2) - ay1.maximum(by1)).clamp(0)
    iou = inter / (aw * ah + bw * bh - inter + eps)

    enclose_w = ax2.maximum(bx2) - ax1.minimum(bx1)
    enclose_h = ay2.maximum(by2) - ay1.minimum(by1)
    center = ((bx1 + bx2 - ax1 - ax2) ** 2 + (by1 + by2 - ay1 - ay2) ** 2) / 4
    distance = center / (enclose_w ** 2 + enclose_h ** 2 + eps)

    aspect = 4 / math.pi ** 2 * (torch.atan(bw / bh) - torch.atan(aw / ah)) ** 2
    with torch.no_grad():
        alpha = aspect / (aspect - iou + 1 + eps)
    return iou - distance - alpha * aspect


class YOLOLoss(nn.Module):
    """loss = 7.5 * CIoU + 0.5 * BCE + 1.5 * L1

    targets: (M, 6) = batch 안의 이미지 번호, class, x1, y1, x2, y2 (pixel)
    """
    def __init__(self, topk=10, box_gain=7.5, cls_gain=0.5, l1_gain=1.5):
        super().__init__()
        self.topk = topk
        self.box_gain = box_gain
        self.cls_gain = cls_gain
        self.l1_gain = l1_gain

    def forward(self, outputs, targets, image_size):
        boxes, scores = outputs["boxes"], outputs["scores"]
        height, width = image_size
        scale = boxes.new_tensor([width, height, width, height])

        target_scores = torch.zeros_like(scores)
        box_loss = l1_loss = boxes.sum() * 0        # 물체가 없는 batch에서도 backward 가능

        for i in range(len(boxes)):
            target = targets[targets[:, 0] == i]
            if len(target) == 0:
                continue
            labels, target_boxes = target[:, 1].long(), target[:, 2:]

            positive, matched, weight = self.assign(
                boxes[i].detach(), scores[i].detach().sigmoid(), outputs["anchors"], labels, target_boxes)
            target_scores[i, positive, labels[matched]] = weight

            pred, true = boxes[i, positive], target_boxes[matched]
            box_loss = box_loss + ((1 - box_ciou(pred, true)) * weight).sum()
            l1_loss = l1_loss + (((pred - true) / scale).abs().mean(dim=-1) * weight).sum()

        total = target_scores.sum().clamp(min=1)
        cls_loss = F.binary_cross_entropy_with_logits(scores, target_scores, reduction="sum")

        box_loss = self.box_gain * box_loss / total
        cls_loss = self.cls_gain * cls_loss / total
        l1_loss = self.l1_gain * l1_loss / total
        return box_loss + cls_loss + l1_loss, {
            "box": box_loss.item(), "cls": cls_loss.item(), "l1": l1_loss.item()}

    @torch.no_grad()
    def assign(self, boxes, scores, anchors, labels, target_boxes):
        """이미지 한 장에서 어떤 예측 위치가 어떤 정답을 담당할지 정한다. (Task-Aligned Assigner)

        반환: 담당 위치 번호 (P,), 담당 정답 번호 (P,), 학습 비중 (P,)
        """
        # 1. 중심이 정답 박스 안에 있는 위치만 후보로 사용. 작은 박스는 16 pixel까지 넓혀 후보를 확보
        center = (target_boxes[:, :2] + target_boxes[:, 2:]) / 2
        half = (target_boxes[:, 2:] - target_boxes[:, :2]).clamp(min=16) / 2
        inside = ((anchors[None] - center[:, None]).abs() < half[:, None]).all(dim=-1)      # (정답, 위치)

        # 2. 클래스 점수와 IoU가 모두 높은 위치를 정답마다 topk개 선택
        iou = box_ciou(target_boxes[:, None], boxes[None]).clamp(min=0) * inside
        metric = scores[:, labels].T.sqrt() * iou ** 6
        top = metric.topk(min(self.topk, metric.shape[1]), dim=1).indices
        selected = torch.zeros_like(inside).scatter_(1, top, True) & inside

        # 3. 한 위치가 여러 정답에 선택되면 IoU가 가장 높은 정답만 담당
        conflict = selected.sum(dim=0) > 1
        best = torch.zeros_like(selected).scatter_(0, iou.argmax(dim=0, keepdim=True), True)
        selected = torch.where(conflict, best, selected)

        # 4. 정답마다 가장 좋은 위치의 비중이 그 IoU와 같아지도록 정규화
        metric, iou = metric * selected, iou * selected
        weight = metric * iou.amax(dim=1, keepdim=True) / (metric.amax(dim=1, keepdim=True) + 1e-9)

        positive = selected.any(dim=0).nonzero().squeeze(1)
        matched = selected[:, positive].int().argmax(dim=0)
        return positive, matched, weight[matched, positive]


# ================================================================
# Post Processing
# ================================================================
@torch.no_grad()
def postprocess(outputs, conf=0.25, iou=0.7, max_det=300):
    """겹치는 박스를 제거하고 이미지마다 (N, 6) = x1, y1, x2, y2, score, class를 반환한다."""
    results = []
    for boxes, scores in zip(outputs["boxes"], outputs["scores"].sigmoid()):
        score, label = scores.max(dim=1)
        
        index = (score > conf).nonzero().squeeze(1)
        keep = batched_nms(boxes[index], score[index], label[index], iou)[:max_det]
        index = index[keep]
        
        results.append(torch.cat([boxes[index], score[index, None], label[index, None].float()], dim=1))
        
    return results
