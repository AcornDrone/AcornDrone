import os
import shutil
import torch

def save_checkpoint(state, is_best, save_path):
    # is no folder
    os.makedirs(save_path, exist_ok=True)
    checkpoint_path = os.path.join(save_path, "unet_checkpoint.pth")
    
    # 현재 checkpoint 저장
    torch.save(state, checkpoint_path)
    
    # save best model
    if is_best:
        best_path = os.path.join(save_path, "unet_best.pth")
        shutil.copyfile(checkpoint_path, best_path)


def resume_checkpoint(model, optimizer, path, device):
    checkpoint = torch.load(path, map_location=device)
    model.load_state_dict(      checkpoint["model"])
    optimizer.load_state_dict(  checkpoint["optimizer"])
    start_epoch =               checkpoint["epoch"]
    best_psnr    =               checkpoint["best_psnr"]
    
    return start_epoch, best_psnr


def load_pretrained(model, path, device):
    checkpoint = torch.load(path, map_location=device)
    state_dict = checkpoint.get("model", checkpoint)
    model.load_state_dict(state_dict)