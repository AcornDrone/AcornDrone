from pydantic import BaseModel, Field
from typing import Literal
from schema.drone_schemas import Drone

from enum import Enum


# 작전지
class AreaSummary(BaseModel):
    area_id: int = Field(ge=1, le=999)
    area_name: str = Field(max_length=50)
    img_count: int = Field(ge=0)

# 드론 이름 및 상태
class DroneSummary(BaseModel):
    drone_id: str = Field(max_length=7)
    drone_name: str = Field(max_length=50)
    status: Literal[0,1,2]
    area: AreaSummary | None

# cctv 탭 초기화면
class CCTVResponse(BaseModel):
    drones: list[DroneSummary]
    default_slots: dict[str, str]

# image 한장
class CCTVImage(BaseModel):
    seq: int = Field(ge=1)
    orig_id: str = Field(max_length=8)

# 작전지당 이미지
class CCTVImageResponse(BaseModel):
    drone_id: str = Field(max_length=7)
    area_id: int = Field(ge=1, le=999)
    itmes: list[CCTVImage]
    next_after: int | None=None

# CCTV-전체화면-원본 클린 비교
class DetailResponse(BaseModel):
    drone_id: str = Field(max_length=7)
    area_id: int = Field(ge=1, le=999)
    orig_id: str = Field(max_length=8)
    original_url: str
    restored_url: str | None
    detected_url: str | None=None
    

# request- 안쓰면 router에서 query로 연결
#api11 request
class CCTVImageRequest(BaseModel):
    area_id: int = Field(ge=1, le=999)
    after: int = Field(default=0, ge=0)
    limit: int = Field(default=10, ge=1, le=50)

#api12 request
class DetailRequest(BaseModel):
    area_id: int = Field(ge=1, le=999)
    orig_id: str = Field(min_length=1, max_length=8)