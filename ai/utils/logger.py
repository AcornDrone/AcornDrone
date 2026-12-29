import logging
import os

def setup_logger(save_path, log_name="train.log"):
    os.makedirs(save_path, exist_ok=True)
    log_path = os.path.join(save_path, log_name)
    
    logger = logging.getLogger("train")
    logger.setLevel(logging.INFO)
    if logger.handlers:
        return logger
    formatter = logging.Formatter("%(asctime)s|%(levelname)s|%(message)s", datefmt='%d-%b-%y %H:%M:%S')
    
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    
    return logger

def connect_ultralytics_log(logger):
    """Ultralytics가 화면에 출력하는 로그를 train.log에도 저장한다."""
    from ultralytics.utils import LOGGER

    for handler in logger.handlers:
        if isinstance(handler, logging.FileHandler) and handler not in LOGGER.handlers:
            LOGGER.addHandler(handler)