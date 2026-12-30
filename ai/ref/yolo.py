"""격자 예측을 실습하는 작은 PyTorch 모델. 입력은 32x32 합성 도형이다."""

from torch import Tensor, nn
from torch.nn import functional as F


GRID = 4
CELL = 8
SIZE = GRID * CELL
COLORS = ("red", "green", "blue")


class CustomYOLO(nn.Module):
    """각 칸에서 [존재 점수, x, y, w, h, 빨강, 초록, 파랑]을 예측한다.

    도형 하나가 한 칸 안에 들어가는 문제로 한정한다. 원본 YOLO 아키텍처나
    사전학습 가중치를 사용하지 않는다.
    """

    def __init__(self):
        super().__init__()
        # 8x8 패치를 한 칸으로 줄인다. [B, 3, 32, 32] -> [B, 64, 4, 4]
        self.backbone = nn.Sequential(
            nn.Conv2d(3, 64, kernel_size=CELL, stride=CELL),
            nn.ReLU(),
            nn.Conv2d(64, 64, kernel_size=1),
            nn.ReLU(),
        )
        self.head = nn.Conv2d(64, 5 + len(COLORS), kernel_size=1)

    def forward(self, images: Tensor) -> Tensor:
        if images.ndim != 4 or images.shape[1:] != (3, SIZE, SIZE):
            raise ValueError(f"Expected [B, 3, {SIZE}, {SIZE}]")
        # 손실 계산 전에는 sigmoid나 softmax를 적용하지 않는다.
        return self.head(self.backbone(images)).permute(0, 2, 3, 1)


def compute_loss(output: Tensor, target: Tensor) -> dict[str, Tensor]:
    """정답 [B, 4, 4, 6]의 마지막 값은 색상 번호다."""
    occupied = target[..., 0].bool()
    positive = output[occupied]
    truth = target[occupied]

    # 이미지마다 양성 1칸, 음성 15칸이므로 두 그룹의 평균을 따로 구한다.
    presence = (
        F.softplus(-positive[:, 0]).mean()
        + F.softplus(output[..., 0][~occupied]).mean()
    )
    # 중심 좌표와 폭, 높이는 해당 칸 크기에 대한 비율이다.
    box = F.mse_loss(positive[:, 1:5].sigmoid(), truth[:, 1:5])
    color = F.cross_entropy(positive[:, 5:], truth[:, 5].long())
    return {"total": presence + 5 * box + color,
            "presence": presence, "box": box, "color": color}
