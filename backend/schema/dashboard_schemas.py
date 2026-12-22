from pydantic import BaseModel, Field

from datetime import datetime
from typing import Annotated, Literal

from cctv_schemas import AreaSummary


### cctv 탭 초기화면
class DashboardResponse(BaseModel):
    drone_id: str = Field(max_length=7)
    drone_name: str = Field(max_length=50)
    status: Literal[0,1,2]
    area: AreaSummary | None
    capture_time: datetime | None = Field( description="Capture time")

    
    
class GraphSeries(BaseModel):
    label: str = Field(description="레이블 이름")
    counts: list[Annotated[int, Field(ge=0)]] = Field(description="시간 순서에 따른 개수")

# 시간별 탐지 상세 그래프
class GraphResponse(BaseModel):
    drone_id: str = Field(max_length=7, description="메인 드론 ID")
    times: list[datetime] = Field(description="X축 집계 시간")
    series: list[GraphSeries] = Field(min_length=7,max_length=7,description="레이블별 그래프 데이터")
    
    
    
# 드론 사용 여부 그래프
class UsageResponse(BaseModel):
    active: int = Field(ge=0, description="Number of active drones")
    idle: int = Field(ge=0, description="Number of idle drones")


class DashboardErrorResponse(BaseModel):
    detail: str=Field(description="요청 실패 사유")
    
    
DashboardResponse
drone_id: str
drone_name: str
status: Literal[0,1,2]
area: AreaSummary | None
capture_time: datetime | None

    