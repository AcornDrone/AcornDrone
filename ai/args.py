import argparse

def main_args():
    parser = argparse.ArgumentParser(description="Weather Robust Object Detection for Drone")
    
    parser.add_argument("--run_name", type=str, default=None, help="runs폴더 이름")
    
    parser.add_argument("--data_dir", type=str, default="./dataset/total", help="dataset dir")
    parser.add_argument("--orig_dir", type=str, default="./dataset/KIIT-MiTA", help="orig clean image dir")
    parser.add_argument("--save_path", type=str, default="checkpoints/",  help="Directory for checkpoints")
    
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--workers",         type=int, default=4,               help="Number of DataLoader workers")
    
    parser.add_argument("--resume",          type=str, default="",              help="Checkpoint path")
    parser.add_argument("-p", "--pretrained", type=str, default="",              help="Use Pretrained model")
    
    
    parser.add_argument("--name", type=str, default="multihead_unet" ,choices=["unet", "multihead_unet"], help="/models/unet의 build_model()")
    parser.add_argument("--base", type=int, default=16, help="기본 채널 수 (클수록 큰 모델)")
    parser.add_argument("--num_classes", type=int, default=5, help= "number of weather classes(clean, dark, fog, dust, rain)")
    #==================================================================================================================
    parser.add_argument("-b","--batch_size", type=int, default=8, help="batch_size")
    parser.add_argument("--epochs",          type=int, default=30,             help="Number of training epochs")
    parser.add_argument("--lr",              type=float, default=5e-4,          help="Initial learning rate")
    parser.add_argument("--alpha", type=float, default=0.1, help="class_loss rate")
    #==================================================================================================================
    
    
    # parser.add_argument("--momentum",        type=float, default=0.9,           help="SGD Momentum")
    # parser.add_argument("--wd",              type=float, default=1e-4,          help="Weight Decay")
    
    
    
    
    
    

    # if args.mode == "train":
    #     train(args)
    # elif args.mode == "test":
    #     test(args)
    # else:
    #     infer(args)
    return parser



def sub_args():
    parser = argparse.ArgumentParser(description="copy args")
    # parser.add_argument("-p", "--pretrained", action="store_true",              help="Use Pretrained model")
    # parser.add_argument("-a","--arch",       type=str, default="resnet18",      help="Model architecture")

    #Training
    # parser.add_argument("--epochs",          type=int, default=10,             help="Number of training epochs")
    # parser.add_argument("-b","--batch-size", type=int, default=128,             help="Mini-batch size")
    # parser.add_argument("--lr",              type=float, default=0.01,          help="Initial learning rate")
    parser.add_argument("--momentum",        type=float, default=0.9,           help="SGD Momentum")
    parser.add_argument("--wd",              type=float, default=1e-4,          help="Weight Decay")

    # System
    # parser.add_argument("--workers",         type=int, default=4,               help="Number of DataLoader workers")

    # Checkpoints
    # parser.add_argument("--resume",          type=str, default="",              help="Checkpoint path")
    # parser.add_argument("--save-path",       type=str, default="checkpoints/",  help="Directory for checkpoints")

    #etc
    # parser.add_argument('--seed',            type=int, default=None,            help='seed for initializing training. ')
    
    # parser.add_argument("mode", choices=["train", "test", "infer"])
    # parser.add_argument("--model", choices=["deep", "hybrid", "prior", "phys", "unet"], default="deep",
    #                     help="deep: 순수 딥러닝(v4), hybrid: 고전 기법+딥러닝 보정(v3), prior: 고전 기법만, phys/unet: 이전 버전")
    parser.add_argument("--tag", default="v4", help="버전 이름. 결과 폴더가 [모델]_[버전] 으로 만들어짐 (예: hybrid_v3)")
    parser.add_argument("--split", choices=["val", "test"], default="test", help="test 모드에서 평가하고 복원할 split")
    # parser.add_argument("--epochs", type=int, default=30, help="전체 데이터를 몇 번 반복 학습할지")
    # parser.add_argument("--batch", type=int, default=8, help="한 번에 학습할 패치 수")
    # parser.add_argument("--lr", type=float, default=5e-4, help="학습률")
    # parser.add_argument("--crop", type=int, default=128, help="학습 패치 크기")
    parser.add_argument("--repeat", type=int, default=0, help="에폭마다 이미지 1장에서 뽑을 패치 수 (0이면 자동: 전체 1, --limit 사용 시 40)")
    # parser.add_argument("--base", type=int, default=16, help="기본 채널 수 (클수록 큰 모델)")
    parser.add_argument("--eval-size", type=int, default=256, help="평가할 때 줄일 크기")
    parser.add_argument("--eval-every", type=int, default=1, help="몇 에폭마다 검증할지")
    # parser.add_argument("--max-side", type=int, default=CACHE_SIDE, help="test/infer 복원 시 최대 변 길이")
    parser.add_argument("--limit", type=int, default=0, help="환경별 사용할 이미지 수 (0이면 전체)")
    parser.add_argument("--input", type=str, default="", help="infer: 복원할 사진 폴더 또는 파일")
    # parser.add_argument("--weather", choices=WEATHERS, help="infer: 사진의 환경 종류")
    parser.add_argument("--identity", type=float, default=0.15, help="학습 때 깨끗한 원본을 입력으로 쓰는 비율")
    parser.add_argument("--gen-thr", type=float, default=0.5, help="신뢰도가 이 값보다 낮은 곳을 생성 영역으로 봄")
    parser.add_argument("--no-gen", action="store_true", help="생성 단계(표시용 D) 끄기")
    parser.add_argument("--data", choices=["synth", "gan", "both"], default="synth",
                        help="학습·평가 데이터: synth(공식 합성), gan(CycleGAN 생성), both(둘 다, train 만)")
    parser.add_argument("--prior-weight", type=float, default=0.2, help="deep: 고전 기법(선생님)을 따르는 정도")
    parser.add_argument("--conf-weight", type=float, default=0.5, help="deep: 신뢰도 학습 비중")
    # parser.add_argument("--seed", type=int, default=42)