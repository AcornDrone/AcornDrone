from pathlib import Path

import torch
from torch.utils.data import DataLoader
from torchvision import transforms

if __package__:
    from .dataset import WeatherDataset
else:
    from dataset import WeatherDataset


def get_mean_std(dataset, batch_size=32):
    """Return the RGB mean and population standard deviation over all pixels."""
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False, num_workers=0)

    channel_sum = torch.zeros(3, dtype=torch.float64)
    channel_sq_sum = torch.zeros(3, dtype=torch.float64)
    num_pixels = 0

    for images, _ in loader:
        images = images.double()
        batch, _, height, width = images.shape
        channel_sum += images.sum(dim=(0, 2, 3))
        channel_sq_sum += images.square().sum(dim=(0, 2, 3))
        num_pixels += batch * height * width

    if num_pixels == 0:
        raise ValueError("No images found. Check the dataset root and split.")

    mean = channel_sum / num_pixels
    variance = channel_sq_sum / num_pixels - mean.square()
    std = variance.clamp_min(0).sqrt()

    return mean, std


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1] / "dataset" / "total"

    # Match the training image size before normalization and augmentation.
    transform = transforms.Compose([
        transforms.Resize((256, 256)),
        transforms.ToTensor(),
    ])

    train_dataset = WeatherDataset(root=root, split="train", transform=transform)
    print(f"Train images: {len(train_dataset)}", flush=True)

    mean, std = get_mean_std(train_dataset)
    print(f"mean = {mean.tolist()}")
    print(f"std  = {std.tolist()}")
    # mean = (0.479293, 0.462307, 0.418472)
    # std = (0.255433, 0.238714, 0.232585)