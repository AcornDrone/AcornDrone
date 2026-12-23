# ai

# 폴더 구조

ai/
├── models/
│   └── unet.py          # U-Net 모델 정의
│
├── utils/
│   ├── dataset.py       # 데이터셋 및 전처리
│   ├── image.py         # 이미지 입출력
│   └── metrics.py       # PSNR, SSIM
│
├── best.pt              # YOLO 가중치
├── main.py              # 전체 실행 흐름
├── train.py             # U-Net 학습
├── restore.py           # 이미지 복원 및 환경 분류 추론
├── detect_image.py      # YOLO 객체 탐지
├── README.md
└── .gitignore


# architecture
          Input Image
               │
           Encoder
               │
          Bottleneck
           │       │
           │       └── AdaptiveAvgPool2d
           │                │
           │             Flatten
           │                │
           │              Linear
           │                │
        Decoder       weather_label
           │
      clean_image

# loss
loss = restoration_loss + alpha * classification_loss