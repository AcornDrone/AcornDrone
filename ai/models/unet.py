import torch
import torch.nn as nn
import torch.nn.functional as F


WEATHERS = ["clean", "dark", "dust", "fog", "rain"]


class ClassificationHead(nn.Sequential):
    def __init__(self, in_channels, num_classes):
        super().__init__()
        self.avgpool = nn.AdaptiveAvgPool2d(1)
        self.flatten = nn.Flatten(1)
        self.fc = nn.Linear(in_channels, num_classes)
        
    def forward(self, x):
        out = self.avgpool(x)
        out = self.flatten(out)
        out = self.fc(out)
        
        return out    
    
class ConvBlock(nn.Module):
    def __init__(self, in_channels, out_channels):
        super().__init__()
        self.body = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, 3, padding=1), 
            nn.LeakyReLU(0.1, inplace=True),
            
            nn.Conv2d(out_channels, out_channels, 3, padding=1), 
            nn.LeakyReLU(0.1, inplace=True),
        )

    def forward(self, x):
        return self.body(x)

class DownBlock(nn.Module):
    def __init__(self, in_channels, out_channels):
        super().__init__()
        self.down = nn.Sequential(
            nn.MaxPool2d(kernel_size=2, stride=2),
            ConvBlock(in_channels, out_channels))
        
    def forward(self, x):
        return self.down(x) 
        

class UpBlock(nn.Module):
    def __init__(self, in_channels, out_channels):
        super().__init__()
        self.up = nn.Sequential(nn.ConvTranspose2d(in_channels, out_channels, kernel_size=2, stride=2))
        self.conv = ConvBlock(out_channels * 2, out_channels)
        
    def forward(self, x, skip):
        x = self.up(x)
        x = torch.cat([x,skip], dim=1)
        out = self.conv(x)
        
        return out
    
    
    
class UNet(nn.Module):
    
    def __init__(self, in_channels, base):
        super().__init__()
        self.enc1 = ConvBlock(in_channels, base)
        self.enc2 = DownBlock(base, base * 2)
        self.enc3 = DownBlock(base * 2, base * 4)
        
        self.mid = DownBlock(base * 4, base * 8)
    
        self.dec3 = UpBlock(base * 8, base * 4)
        self.dec2 = UpBlock(base * 4, base * 2)
        self.dec1 = UpBlock(base * 2, base)
        
        self.out = nn.Conv2d(base, in_channels, kernel_size=1) 
        
    def encode(self, x):
        e1 = self.enc1(x)
        e2 = self.enc2(e1)
        e3 = self.enc3(e2)
        
        m = self.mid(e3)
        return e1, e2, e3, m
        
    def decode(self, e1, e2, e3, m):
        d3 = self.dec3(m,  e3)
        d2 = self.dec2(d3, e2)
        d1 = self.dec1(d2, e1)
        
        return d1
    
    def forward(self, x):
        e1, e2, e3, m = self.encode(x)
        
        features = self.decode(e1, e2, e3, m)
        
        residual = self.out(features)
        
        restored_images = torch.clamp(x + residual, 0, 1)

        return restored_images, m
        

class MultiHeadUNet(UNet):
    def __init__(self, in_channels=3, base=16, num_classes=5):
        super().__init__(in_channels=in_channels, base=base)
        self.classification_head = ClassificationHead(in_channels=base * 8, num_classes=num_classes)
        


def build_model(name, base=16, num_classes=5):
    if name == "unet":
        
        return UNet(in_channels=3, base=base)
    if name == "multihead_unet":
        return MultiHeadUNet(in_channels=3, base=base, num_classes=num_classes)
    
    raise ValueError(f"Unknown model: {name}")





# =======================================================================
class UNet2(nn.Module):
    """3단계로 줄였다 키우는 U-Net. weather는 쓰지 않음 (블랙박스 방식)"""
    multiple = 8

    def __init__(self, base=16, cin=3):
        super().__init__()
        c1, c2, c3, c4 = base, base * 2, base * 4, base * 8
        self.enc1, self.enc2, self.enc3 = ConvBlock(cin, c1), ConvBlock(c1, c2), ConvBlock(c2, c3)
        self.mid = ConvBlock(c3, c4)
        self.up3, self.dec3 = nn.ConvTranspose2d(c4, c3, 2, stride=2), ConvBlock(c3 * 2, c3)
        self.up2, self.dec2 = nn.ConvTranspose2d(c3, c2, 2, stride=2), ConvBlock(c2 * 2, c2)
        self.up1, self.dec1 = nn.ConvTranspose2d(c2, c1, 2, stride=2), ConvBlock(c1 * 2, c1)
        self.out = nn.Conv2d(c1, 3, 1)

    def features(self, x):
        e1 = self.enc1(x)
        e2 = self.enc2(F.max_pool2d(e1, 2))
        e3 = self.enc3(F.max_pool2d(e2, 2))
        m = self.mid(F.max_pool2d(e3, 2))
        d3 = self.dec3(torch.cat([self.up3(m), e3], dim=1))
        d2 = self.dec2(torch.cat([self.up2(d3), e2], dim=1))
        return self.dec1(torch.cat([self.up1(d2), e1], dim=1))

    def forward(self, x, weather=None):
        return torch.clamp(x + self.out(self.features(x)), 0, 1)


class HybridRestore(nn.Module):
    """
    v3: 고전 기법 결과 P 를 출발점으로, 딥러닝은 '얼마나 고칠지'만 학습 (최대 ±max_fix)
    입력: [원래 입력 3 | P 3 | 신뢰도 C 1] + 환경 정보 4 = 11채널
    출력: R = P + max_fix * tanh(보정값)
    출력층을 0으로 시작 -> 학습 전에는 고전 기법과 똑같음. 학습은 고전 기법보다 나아지는 방향으로만 진행
    """
    multiple = 8
    max_fix = 0.3

    def __init__(self, base=16):
        super().__init__()
        self.net = UNet(base, cin=7 + len(WEATHERS))
        nn.init.zeros_(self.net.out.weight)
        nn.init.zeros_(self.net.out.bias)

    def forward(self, x, weather):
        n, _, h, w = x.shape
        cond = F.one_hot(weather, len(WEATHERS)).float()[:, :, None, None].expand(n, len(WEATHERS), h, w)
        fix = self.net.out(self.net.features(torch.cat([x, cond], dim=1)))
        return torch.clamp(x[:, 3:6] + self.max_fix * torch.tanh(fix), 0, 1)


class DeepRestore(nn.Module):
    """
    v4: 순수 딥러닝 복원. 복원할 때는 [입력 사진 + 환경 정보]만 쓰고 공식 계산을 하지 않음
    출력 2개
      R : 복원 이미지 = 입력 + 보정값 (보정값 0에서 출발)
      C : 신뢰도 지도 (0~1) -> 생성 단계에서 채울 곳을 정함
    학습 때만 고전 기법을 '선생님'으로 사용
      손실 = |R - 원본|  +  prior_weight * |R - 고전 기법 결과|  +  conf_weight * |C - 고전 기법 신뢰도|
      두 번째 항: 합성 데이터만 외우지 말고 실제 사진에서도 통하는 공식의 방향을 따르게 함
    """
    multiple = 16
    predicts_conf = True

    def __init__(self, base=16):
        super().__init__()
        c1, c2, c3, c4, c5 = base, base * 2, base * 4, base * 8, base * 16
        self.enc1 = ConvBlock(3 + len(WEATHERS), c1)
        self.enc2, self.enc3, self.enc4 = ConvBlock(c1, c2), ConvBlock(c2, c3), ConvBlock(c3, c4)
        self.mid = ConvBlock(c4, c5)
        self.up4, self.dec4 = nn.ConvTranspose2d(c5, c4, 2, stride=2), ConvBlock(c4 * 2, c4)
        self.up3, self.dec3 = nn.ConvTranspose2d(c4, c3, 2, stride=2), ConvBlock(c3 * 2, c3)
        self.up2, self.dec2 = nn.ConvTranspose2d(c3, c2, 2, stride=2), ConvBlock(c2 * 2, c2)
        self.up1, self.dec1 = nn.ConvTranspose2d(c2, c1, 2, stride=2), ConvBlock(c1 * 2, c1)
        self.head_r = nn.Conv2d(c1, 3, 3, padding=1)      # 보정값
        self.head_c = nn.Conv2d(c1, 1, 3, padding=1)      # 신뢰도
        nn.init.zeros_(self.head_r.weight)
        nn.init.zeros_(self.head_r.bias)                  # 학습 전: 입력 그대로
        nn.init.constant_(self.head_c.bias, 3.0)          # 학습 전: 신뢰도 높음

    def forward(self, x, weather, return_conf=False):
        x = x[:, :3]                                      # 7채널이 들어와도 사진 3채널만 사용
        n, _, h, w = x.shape
        cond = F.one_hot(weather, len(WEATHERS)).float()[:, :, None, None].expand(n, len(WEATHERS), h, w)
        e1 = self.enc1(torch.cat([x, cond], dim=1))
        e2 = self.enc2(F.max_pool2d(e1, 2))
        e3 = self.enc3(F.max_pool2d(e2, 2))
        e4 = self.enc4(F.max_pool2d(e3, 2))
        m = self.mid(F.max_pool2d(e4, 2))
        d4 = self.dec4(torch.cat([self.up4(m), e4], dim=1))
        d3 = self.dec3(torch.cat([self.up3(d4), e3], dim=1))
        d2 = self.dec2(torch.cat([self.up2(d3), e2], dim=1))
        f = self.dec1(torch.cat([self.up1(d2), e1], dim=1))
        R = torch.clamp(x + self.head_r(f), 0, 1)
        if return_conf:
            return R, torch.sigmoid(self.head_c(f))
        return R


class PriorOnly(nn.Module):
    """고전 기법만 (학습 없음). 입력 7채널 중 P 를 그대로 반환"""
    multiple = 1

    def forward(self, x, weather=None):
        return x[:, 3:6]


class PhysRestore(nn.Module):
    """
    v1, v2 물리 기반 모델 (이전 버전, 비교용)
    t(투과율), A(대기광), S(빗줄기 층), a(밝기 곡선)를 추정해 수식으로 복원한 뒤 보정망으로 다듬음
    """
    multiple = 16
    curve_steps = 8

    def __init__(self, base=16):
        super().__init__()
        c1, c2, c3, c4, c5 = base, base * 2, base * 4, base * 8, base * 16
        self.enc1 = ConvBlock(3 + len(WEATHERS), c1)
        self.enc2, self.enc3, self.enc4 = ConvBlock(c1, c2), ConvBlock(c2, c3), ConvBlock(c3, c4)
        self.mid = ConvBlock(c4, c5)
        self.up4, self.dec4 = nn.ConvTranspose2d(c5, c4, 2, stride=2), ConvBlock(c4 * 2, c4)
        self.up3, self.dec3 = nn.ConvTranspose2d(c4, c3, 2, stride=2), ConvBlock(c3 * 2, c3)
        self.up2, self.dec2 = nn.ConvTranspose2d(c3, c2, 2, stride=2), ConvBlock(c2 * 2, c2)
        self.up1, self.dec1 = nn.ConvTranspose2d(c2, c1, 2, stride=2), ConvBlock(c1 * 2, c1)

        self.head_t = nn.Conv2d(c1, 1, 3, padding=1)
        self.head_s = nn.Conv2d(c1, 3, 3, padding=1)
        self.head_a = nn.Sequential(nn.Linear(c5 + len(WEATHERS), 32),
                                    nn.LeakyReLU(0.1, inplace=True), nn.Linear(32, 3))
        self.head_curve = nn.Conv2d(c1, 3 * self.curve_steps, 3, padding=1)
        self.refine = nn.Sequential(
            nn.Conv2d(3 + c1, c1, 3, padding=1), nn.LeakyReLU(0.1, inplace=True),
            nn.Conv2d(c1, 3, 3, padding=1))

        nn.init.constant_(self.head_t.bias, 3.0)
        nn.init.constant_(self.head_s.bias, -5.0)
        nn.init.zeros_(self.head_curve.weight)
        nn.init.zeros_(self.head_curve.bias)

    def forward(self, x, weather, return_parts=False):
        n, _, h, w = x.shape
        onehot = F.one_hot(weather, len(WEATHERS)).float()
        cond = onehot[:, :, None, None].expand(n, len(WEATHERS), h, w)

        e1 = self.enc1(torch.cat([x, cond], dim=1))
        e2 = self.enc2(F.max_pool2d(e1, 2))
        e3 = self.enc3(F.max_pool2d(e2, 2))
        e4 = self.enc4(F.max_pool2d(e3, 2))
        m = self.mid(F.max_pool2d(e4, 2))
        d4 = self.dec4(torch.cat([self.up4(m), e4], dim=1))
        d3 = self.dec3(torch.cat([self.up3(d4), e3], dim=1))
        d2 = self.dec2(torch.cat([self.up2(d3), e2], dim=1))
        f = self.dec1(torch.cat([self.up1(d2), e1], dim=1))

        t = 0.05 + 0.95 * torch.sigmoid(self.head_t(f))
        g = torch.cat([m.mean(dim=(2, 3)), onehot], dim=1)
        A = torch.sigmoid(self.head_a(g))[:, :, None, None]
        S = F.softplus(self.head_s(f))
        alphas = torch.tanh(self.head_curve(f))

        is_rain = (weather == W2I["rain"]).float()[:, None, None, None]
        is_dark = (weather == W2I["dark"]).float()[:, None, None, None]
        j_haze = (x - S * is_rain - A * (1 - t)) / t
        j_dark = x
        for k in range(self.curve_steps):
            a = alphas[:, 3 * k:3 * k + 3]
            j_dark = j_dark + a * j_dark * (1 - j_dark)
        j = torch.clamp(is_dark * j_dark + (1 - is_dark) * j_haze, 0, 1)
        out = torch.clamp(j + 0.2 * torch.tanh(self.refine(torch.cat([j, f], dim=1))), 0, 1)
        if return_parts:
            return out, {"t": t, "A": A, "S": S, "physics": j}
        return out


# def build_model(name, base):
#     if name == "hybrid":
#         return HybridRestore(base)
#     if name == "prior":
#         return PriorOnly()
#     if name == "deep":
#         return DeepRestore(base)
#     if name == "phys":
#         return PhysRestore(base)
#     if name == "unet":
#         return UNet(base)

def test_unet(device, images, clean_images):
    # device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
    model = UNet(in_channels=3, base=16)
    model.to(device)
    
    print(model)
    
    # images = torch.rand(8,3,224,224, device=device)
    # clean_images = torch.rand(8,3,224,224, device=device)
    
    
    restored_images, _ = model(images)
    
    criterion = nn.L1Loss()
    loss = criterion(restored_images, clean_images)
    
    loss.backward()
    
    assert images.shape == restored_images.shape
    assert restored_images.min() >= 0
    assert restored_images.max() <= 1
    assert model.out.weight.grad is not None
    total_params = sum(p.numel() for p in model.parameters())

    print(f"Total Parameters : {total_params:,}")
    

def test_multihead_unet(device, images, clean_images, targets):
            
    model = MultiHeadUNet(in_channels=3, base=16, num_classes=5)
    model.to(device)
    
    print(model)
    
    # images = torch.rand(8,3,224,224, device=device)
    # clean_images = torch.rand(8,3,224,224, device=device)
    
    
    restored_images, m = model(images)
    
    weather_logits = model.classification_head(m)
    
    criterion_rec = nn.L1Loss()
    criterion_cls = nn.CrossEntropyLoss()
    
    restore_loss = criterion_rec(restored_images, clean_images)
    class_loss = criterion_cls(weather_logits, targets)
    
    loss = restore_loss + 0.1 * class_loss
    
    loss.backward()
    
    assert images.shape == restored_images.shape
    assert weather_logits.shape == (images.size(0), 5)

    assert restored_images.min() >= 0
    assert restored_images.max() <= 1

    # Check Gradient
    assert model.enc1.body[0].weight.grad is not None
    assert model.out.weight.grad is not None
    assert model.classification_head.fc.weight.grad is not None
    
    total_params = sum(p.numel() for p in model.parameters())
    print(f"Input Image     : {images.shape}")
    print(f"Restored Image  : {restored_images.shape}")
    print(f"Weather Logits  : {weather_logits.shape}")
    print(f"Weather Labels  : {targets.shape}")

    print(f"Restore Loss    : {restore_loss.item():.4f}")
    print(f"Class Loss      : {class_loss.item():.4f}")
    print(f"Total Loss      : {loss.item():.4f}")

    print(f"Total Parameters: {total_params:,}")

if __name__ == "__main__":
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    images = torch.rand(8,3,224,224, device=device)
    clean_images = torch.rand(8,3,224,224, device=device)
    targets = torch.randint(0,5,(8,), device=device)
    
    # test_unet(device, images, clean_images)
    test_multihead_unet(device, images, clean_images, targets)