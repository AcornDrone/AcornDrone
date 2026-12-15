from pydantic import BaseModel, Field
from .drone_schemas import Drone
from datetime import datetime
from typing import Annotated

# 작전지 별로 테스트 영상을 배치할거라 video_url을 밖으로 뺌 join 활용
class DashboardResponse(BaseModel):
    drone: Drone = Field(description="Drone information")
    capture_time: datetime = Field(default=None, description="Capture time")
    input_url: str = Field(default=None, description="Input video source URL")
    restored_url: str = Field(default=None, description="Restored video source URL")
    result_url: str = Field(default=None, description="Result video source URL")


class GraphPoint(BaseModel):
    time: datetime = Field(default=None, description="집계 시간")
    counts: dict[str, Annotated[int,Field(ge=0)]]=Field(description="class counts")


class GraphResponse(BaseModel):
    drone_id: str = Field(default=None, description="Drone ID")
    graph_data: dict = Field(default=None, description="Graph data for the drone")

class UsageResponse(BaseModel):
    active: int = Field(ge=0, description="Number of active drones")
    idle: int = Field(ge=0, description="Number of idle drones")
    
class DashboardErrorResponse(BaseModel):
    detail: str=Field(description="요청 실패 사유")
    
class GraphSeries(BaseModel):

    label: str = Field(
        description="레이블 이름"
    )

    counts: list[Annotated[int, Field(ge=0)]] = Field(
        description="시간 순서에 따른 개수"
    )


class GraphResponse(BaseModel):

    drone_id: str = Field(
        description="메인 드론 ID"
    )

    times: list[datetime] = Field(
        description="X축 집계 시간"
    )

    series: list[GraphSeries] = Field(
        min_length=7,
        max_length=7,
        description="레이블별 그래프 데이터"
    )