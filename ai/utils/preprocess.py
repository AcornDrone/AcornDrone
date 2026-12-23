import cv2
import numpy as np
import torch


import random
from torchvision import transforms
from torchvision.transforms import functional as TF


class TrainTransform:
    def __init__(self, crop_size=224):
        self.crop_size = crop_size
    def __call__(self, image, clean_image):
        
        if image.size != clean_image.size:
            raise ValueError("Input image and Clean image sizes must match")
        width, height = image.size
        
        if min(width, height) < self.crop_size:
            image       = TF.resize(image, self.crop_size)
            clean_image = TF.resize(clean_image, self.crop_size)
        
        i, j, h, w = transforms.RandomCrop.get_params(
            image, output_size=(self.crop_size, self.crop_size)
        )
        
        image       = TF.crop(image, i, j, h, w)
        clean_image = TF.crop(clean_image, i, j, h, w)
        
        
        if random.random() < 0.5:
            image       = TF.hflip(image)
            clean_image = TF.hflip(clean_image)
                    
        if random.random() < 0.5:
            image       = TF.vflip(image)
            clean_image = TF.vflip(clean_image)
                        
        image       = TF.to_tensor(image)
        clean_image = TF.to_tensor(clean_image)
        
        return image, clean_image
    
class ValTransform:
    def __init__(self, image_size=224):
        self.image_size = image_size

    def __call__(self, image, clean_image):

        if image.size != clean_image.size:
            raise ValueError("Input and clean image sizes must match.")

        # Resize
        image       = TF.resize(image, (self.image_size, self.image_size))
        clean_image = TF.resize(clean_image, (self.image_size, self.image_size))

        # To Tensor
        image       = TF.to_tensor(image)
        clean_image = TF.to_tensor(clean_image)

        return image, clean_image






#=====================================================================
def read_image(path, flag=cv2.IMREAD_COLOR):
    img = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), flag)
    if img is None:
        raise FileNotFoundError(path)
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB) if img.ndim == 3 else img


def limit_side(img, max_side):
    """최대 변을 max_side 이하로 줄임"""
    h, w = img.shape[:2]
    s = max_side / max(h, w)
    if s >= 1:
        return img
    return cv2.resize(img, (max(1, round(w * s)), max(1, round(h * s))), interpolation=cv2.INTER_AREA)


def to_tensor(a):
    if a.ndim == 2:
        a = a[..., None]
    return torch.from_numpy(np.ascontiguousarray(a)).permute(2, 0, 1).float() / 255.0


