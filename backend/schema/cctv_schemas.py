from pydantic import BaseModel, Field

from schema.drone_schemas import Drone

class CCTVResponse(BaseModel):
    drone: Drone = Field(default=None, description="Drone information")
    video_url: str | None = Field(default=None, description="Video source URL")
    restored_url: str | None = Field(default=None, description="Restored video source URL")
    result_url: str | None = Field(default=None, description="Result video source URL")

class DetailsResponse(BaseModel):
    original_url: str | None= Field(default=None, description="Preview video source URL")
    current_url: str | None= Field(default=None, description="Current video source URL")
    
    