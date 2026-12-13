from pydantic import BaseModel, Field

from schema.drone_schemas import Drone

class CCTVResponse(BaseModel):
    drone: Drone = Field(description="Drone information")
    video_url: str | None= Field(description="Video source URL")
    restored_url: str | None= Field(description="Restored video source URL")
    result_url: str | None= Field(description="Result video source URL")
    
class PreivewResponse(BaseModel):
    original_url: str | None= Field(description="Preview video source URL")
    current_url: str | None= Field(description="Current video source URL")
    
    