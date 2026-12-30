import torch

from torch import nn, Tensor
from ultralytics import YOLO
from ultralytics.cfg import get_cfg


class CustomYOLO(nn.Module):

    def __init__(
        self,
        weights: str = "yolo26s.pt",
        freeze_backbone: bool = False
    ):
        super().__init__()

        # COCO pretrained YOLO26s
        yolo = YOLO(weights)

        # 실제 PyTorch DetectionModel
        self.detector = yolo.model.float()

        # 공식 Loss 계산에 필요한 설정
        cfg = get_cfg()

        if isinstance(self.detector.args, dict):
            vars(cfg).update(self.detector.args)

        self.detector.args = cfg

        self.names = self.detector.names
        self.num_classes = len(self.names)

        # YOLO26 공식 구조 확인
        if len(self.detector.model) != 24:
            raise ValueError(
                "Expected YOLO26 detection architecture "
                "with 24 top-level modules."
            )

        if list(self.detector.model[-1].f) != [16, 19, 22]:
            raise ValueError("Unexpected detection head connections.")

        # 사전학습 모델의 gradient 활성화
        self.detector.requires_grad_(True)

        if freeze_backbone:
            self.freeze_backbone()

        self.train()

    @property
    def layers(self):
        return self.detector.model

    # ----------------------------------
    # Backbone
    # ----------------------------------
    def backbone(self, x: Tensor):

        m = self.layers

        x = m[0](x)      # Conv
        x = m[1](x)      # Conv
        x = m[2](x)      # C3k2

        x = m[3](x)      # Downsample
        p3 = m[4](x)     # P3 / 8

        x = m[5](p3)     # Downsample
        p4 = m[6](x)     # P4 / 16

        x = m[7](p4)     # Downsample
        x = m[8](x)      # C3k2

        x = m[9](x)      # SPPF
        p5 = m[10](x)    # C2PSA

        return p3, p4, p5

    # ----------------------------------
    # Neck
    # ----------------------------------
    def neck(
        self,
        p3: Tensor,
        p4: Tensor,
        p5: Tensor
    ):

        m = self.layers

        # Top-down
        x = m[11](p5)
        x = m[12]([x, p4])
        n4 = m[13](x)

        x = m[14](n4)
        x = m[15]([x, p3])
        n3 = m[16](x)

        # Bottom-up
        x = m[17](n3)
        x = m[18]([x, n4])
        out4 = m[19](x)

        x = m[20](out4)
        x = m[21]([x, p5])
        out5 = m[22](x)

        return n3, out4, out5

    # ----------------------------------
    # Detection Head
    # ----------------------------------
    def head(
        self,
        p3: Tensor,
        p4: Tensor,
        p5: Tensor
    ):
        return self.layers[23]([p3, p4, p5])

    # ----------------------------------
    # Forward
    # ----------------------------------
    def forward(
        self,
        images: Tensor,
        return_features: bool = False
    ):

        if images.ndim != 4:
            raise ValueError("Expected [B, C, H, W]")

        if images.shape[1] != 3:
            raise ValueError("Expected RGB images")

        h, w = images.shape[-2:]

        if h % 32 != 0 or w % 32 != 0:
            raise ValueError(
                "Height and width must be multiples of 32"
            )

        # Backbone
        p3, p4, p5 = self.backbone(images)

        # Neck
        f3, f4, f5 = self.neck(p3, p4, p5)

        # Head
        predictions = self.head(f3, f4, f5)

        if return_features:
            return {
                "predictions": predictions,
                "backbone": {
                    "p3": p3,
                    "p4": p4,
                    "p5": p5
                },
                "neck": {
                    "p3": f3,
                    "p4": f4,
                    "p5": f5
                }
            }

        return predictions

    # ----------------------------------
    # Official Detection Loss
    # ----------------------------------
    def compute_loss(
        self,
        images: Tensor,
        targets: dict,
        predictions=None
    ):

        if not self.training:
            raise RuntimeError(
                "Call model.train() before compute_loss()."
            )

        batch = {
            "img": images,
            "batch_idx": targets["batch_idx"].to(
                images.device
            ).long().reshape(-1),

            "cls": targets["cls"].to(
                images.device
            ).float().reshape(-1, 1),

            "bboxes": targets["bboxes"].to(
                images.device
            ).float().reshape(-1, 4)
        }

        if predictions is None:
            predictions = self.forward(images)

        loss, loss_items = self.detector.loss(
            batch,
            preds=predictions
        )

        return {
            "total": loss.sum(),
            "items": loss_items.detach()
        }

    # ----------------------------------
    # Freeze / Unfreeze
    # ----------------------------------
    def freeze_backbone(self):

        self.backbone_frozen = True

        for layer in self.layers[:11]:
            layer.requires_grad_(False)
            layer.eval()

    def unfreeze_backbone(self):

        self.backbone_frozen = False

        for layer in self.layers[:11]:
            layer.requires_grad_(True)
            layer.train(self.training)

    def train(self, mode: bool = True):

        super().train(mode)

        if getattr(self, "backbone_frozen", False):
            for layer in self.layers[:11]:
                layer.eval()

        return self

    # ----------------------------------
    # Model Information
    # ----------------------------------
    def model_info(self):

        total = sum(
            p.numel()
            for p in self.parameters()
        )

        trainable = sum(
            p.numel()
            for p in self.parameters()
            if p.requires_grad
        )

        print(f"Classes    : {self.num_classes}")
        print(f"Parameters : {total:,}")
        print(f"Trainable  : {trainable:,}")
        print(f"Frozen     : {total - trainable:,}")