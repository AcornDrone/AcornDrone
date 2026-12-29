# ai

# 폴더 구조

~~~text
AcornDrone/
|-- args/
|   |-- args_unet.py
|   +-- args_yolo.py
+-- ai/
    |-- train/
    |   |-- train_unet.py
    |   |-- train_unet_colab.py
    |   |-- train_yolo.py
    |   +-- train_yolo_colab.py
    |-- test/
    |   |-- test_unet.py
    |   |-- test_unet_colab.py
    |   |-- test_yolo.py
    |   +-- test_yolo_colab.py
    |-- models/
    |-- utils/
    |-- create_dataset.py
    +-- yolo_best.pt
~~~

~~~sh
python -m ai.train.train_unet --help
python -m ai.test.test_unet --help
python -m ai.train.train_yolo --help
python -m ai.test.test_yolo --help
~~~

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