import numpy as np
import torch
import matplotlib.pyplot as plt

from PIL import Image, ImageDraw
from torchvision.transforms import v2 as transforms

def create_dummy_image():

    image = Image.new("RGB", (512, 512), "white")
    draw = ImageDraw.Draw(image)

    for row in range(8):
        for col in range(8):

            x = col * 64
            y = row * 64

            color = (row * 30, col * 30, 150)

            draw.rectangle(
                (x, y, x + 63, y + 63),
                fill=color,
                outline="white"
            )

            draw.text(
                (x + 20, y + 25),
                f"{row},{col}",
                fill="white"
            )

    # Clean Image
    clean_image = image.copy()

    # Dummy Fog Image
    fog = Image.new("RGB", image.size, "white")
    image = Image.blend(image, fog, alpha=0.4)

    return image, clean_image 


def main():
    
    train_transform = transforms.Compose([transforms.ToImage(),
                                            transforms.RandomCrop(224, pad_if_needed=True), 
                                            transforms.RandomHorizontalFlip(),
                                            transforms.RandomVerticalFlip(), 
                                            transforms.ToDtype(torch.float32, scale=True)])
    
    image, clean_image = create_dummy_image()
    
    _, axes = plt.subplots(2,5,figsize=(16,7))
            
    axes[0, 0].imshow(image)
    axes[0, 0].set_title("Input Image")

    axes[1, 0].imshow(clean_image)
    axes[1, 0].set_title("Clean Image")

    for i in range(1, 5):

        input_tensor, clean_tensor = train_transform(image, clean_image)

        axes[0, i].imshow(input_tensor.permute(1, 2, 0))
        axes[0, i].set_title(f"Input {i}")

        axes[1, i].imshow(clean_tensor.permute(1, 2, 0))
        axes[1, i].set_title(f"Clean {i}")

        print(f"Transform [{i}]")
        print("Input Shape :", input_tensor.shape)
        print("Clean Shape :", clean_tensor.shape)
        print("Data Type   :", input_tensor.dtype)
        print("Input Range :", input_tensor.min().item(), input_tensor.max().item())
        print("Clean Range :", clean_tensor.min().item(), clean_tensor.max().item())
        print()

    for ax in axes.flat:
        ax.axis("off")

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()