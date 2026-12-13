from pydantic import Basemodel, Field
from drone_schemas import Drone

# 작전지 별로 테스트 영상을 배치할거라 video_url을 밖으로 뺌 join 활용
class DashboardResponse(BaseModel):
    drone: Drone = Field(description="Drone information")
    video_url: str = Field(description="Video source URL")
    restored_url: str = Field(description="Restored video source URL")
    result_url: str = Field(description="Result video source URL")
    
class GraphResponse(BaseModel):
    drone_id: str = Field(description="Drone ID")
    result_url: str = Field(description="Result video source URL")
    graph_data: dict = Field(description="Graph data for the drone")
    
class UsageResponse(BaseModel):
    active: int
    idle: int