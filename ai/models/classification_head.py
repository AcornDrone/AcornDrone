import torch.nn as nn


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