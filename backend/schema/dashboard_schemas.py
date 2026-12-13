from pydantic import BaseModel, Field
from .drone_schemas import Drone

# 작전지 별로 테스트 영상을 배치할거라 video_url을 밖으로 뺌 join 활용
class DashboardResponse(BaseModel):
    drone: Drone = Field(default=None, description="Drone information")
    video_url: str = Field(default=None, description="Video source URL")
    restored_url: str = Field(default=None, description="Restored video source URL")
    result_url: str = Field(default=None, description="Result video source URL")

class GraphResponse(BaseModel):
    drone_id: str = Field(default=None, description="Drone ID")
    result_url: str = Field(default=None, description="Result video source URL")
    graph_data: dict = Field(default=None, description="Graph data for the drone")

class UsageResponse(BaseModel):
    active: int = Field(default=None, description="Number of active drones")
    idle: int = Field(default=None, description="Number of idle drones")