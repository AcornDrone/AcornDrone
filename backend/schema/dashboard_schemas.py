from pydantic import BaseModel, Field

from datetime import datetime
from typing import Annotated, Literal


class MainDrone(BaseModel):
    drone_id: str = Field(max_length=7, description="Drone ID")
    status: Literal[0,1,2]
    drone_name: str  = Field(max_length=50, description="Drone name")
    area_name: str | None = Field(max_length=50,description="Area name")

# 작전지 별로 테스트 영상을 배치할거라 video_url을 밖으로 뺌 join 활용
class DashboardResponse(BaseModel):
    drone: MainDrone = Field(description="Drone information")
    capture_time: datetime | None = Field( description="Capture time")
    orig_url: str | None = Field(description="Input video source URL")
    restored_url: str | None = Field(description="Restored video source URL")
    detect_url: str | None = Field(description="Result video source URL")




    
class GraphSeries(BaseModel):
    label: str = Field(description="레이블 이름")
    counts: list[Annotated[int, Field(ge=0)]] = Field(description="시간 순서에 따른 개수")


class GraphResponse(BaseModel):
    drone_id: str = Field(max_length=7, description="메인 드론 ID")
    times: list[datetime] = Field(description="X축 집계 시간")
    series: list[GraphSeries] = Field(min_length=7,max_length=7,description="레이블별 그래프 데이터")
    
    
class UsageResponse(BaseModel):
    active: int = Field(ge=0, description="Number of active drones")
    idle: int = Field(ge=0, description="Number of idle drones")


class DashboardErrorResponse(BaseModel):
    detail: str=Field(description="요청 실패 사유")