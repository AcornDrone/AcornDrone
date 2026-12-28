import torch
import torch.nn as nn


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
        
        
class DeepUNet(nn.Module):
    
    def __init__(self, in_channels, base):
        super().__init__()
        self.enc1 = ConvBlock(in_channels, base)
        self.enc2 = DownBlock(base, base * 2)
        self.enc3 = DownBlock(base * 2, base * 4)
        self.enc4 = DownBlock(base * 4, base * 8)
        
        self.mid = DownBlock(base * 8, base * 16)

        self.dec4 = UpBlock(base * 16, base * 8)
        self.dec3 = UpBlock(base * 8, base * 4)
        self.dec2 = UpBlock(base * 4, base * 2)
        self.dec1 = UpBlock(base * 2, base)
        
        self.out = nn.Conv2d(base, in_channels, kernel_size=1) 
        
    def encode(self, x):
        e1 = self.enc1(x)
        e2 = self.enc2(e1)
        e3 = self.enc3(e2)
        e4 = self.enc4(e3)
        m = self.mid(e4)
        return e1, e2, e3, e4, m
        
    def decode(self, e1, e2, e3, e4, m):
        d4 = self.dec4(m, e4)
        d3 = self.dec3(d4,  e3)
        d2 = self.dec2(d3, e2)
        d1 = self.dec1(d2, e1)
        
        return d1
    
    def forward(self, x):
        e1, e2, e3, e4, m = self.encode(x)
        
        features = self.decode(e1, e2, e3, e4, m)
        
        residual = self.out(features)
        
        restored_images = torch.clamp(x + residual, 0, 1)

        return restored_images, m

class DeepMultiHeadUNet(DeepUNet):
    def __init__(self, in_channels=3, base=16, num_classes=5):
        super().__init__(in_channels=in_channels, base=base)
        self.classification_head = ClassificationHead(in_channels=base * 16, num_classes=num_classes)
        


def build_model(name, base=16, num_classes=5):
    if name == "unet":
        return UNet(in_channels=3, base=base)
    
    if name == "multihead_unet":
        return MultiHeadUNet(in_channels=3, base=base, num_classes=num_classes)
    
    if name == "deep_multihead_unet":
        return DeepMultiHeadUNet(in_channels=3, base=base, num_classes=num_classes)
    
    raise ValueError(f"Unknown model: {name}")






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