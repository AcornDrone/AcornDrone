"""커스텀 데이터셋 인터페이스. 기존 dataset.py의 클래스는 변경하지 않는다."""

from abc import ABC, abstractmethod
from typing import NamedTuple

from torch import Tensor
from torch.utils.data import Dataset


class Sample(NamedTuple):
    image: Tensor
    target: object


class CustomYOLODataset(Dataset, ABC):
    """데이터 원본과 무관한 샘플 조회 규약."""

    @abstractmethod
    def __len__(self) -> int:
        raise NotImplementedError

    @abstractmethod
    def __getitem__(self, index: int) -> Sample:
        raise NotImplementedError
