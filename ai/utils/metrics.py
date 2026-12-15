import cv2
import torch
import torch.nn.functional as F



#!!

def psnr(pred, target):
    # 입력 = 정답인 경우 무한대로 튀지 않게 50dB 상한
    mse = F.mse_loss(pred, target, reduction="none").mean(dim=(1, 2, 3))
    return torch.clamp(10 * torch.log10(1.0 / torch.clamp(mse, min=1e-10)), max=50.0).tolist()


def ssim(pred, target):
    c1, c2 = 0.01 ** 2, 0.03 ** 2
    k = torch.tensor(cv2.getGaussianKernel(11, 1.5) @ cv2.getGaussianKernel(11, 1.5).T, dtype=pred.dtype, device=pred.device)
    k = k.expand(3, 1, 11, 11)
    blur = lambda t: F.conv2d(t, k, padding=5, groups=3)
    mu_x, mu_y = blur(pred), blur(target)
    sxx = blur(pred * pred) - mu_x ** 2
    syy = blur(target * target) - mu_y ** 2
    sxy = blur(pred * target) - mu_x * mu_y
    m = ((2 * mu_x * mu_y + c1) * (2 * sxy + c2)) / ((mu_x ** 2 + mu_y ** 2 + c1) * (sxx + syy + c2))
    return m.mean(dim=(1, 2, 3)).tolist()

