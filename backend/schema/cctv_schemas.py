from pydantic import BaseModel, Field

from schema.drone_schemas import Drone

from enum import Enum


class CCTVResponse2(BaseModel):
    drone: Drone = Field(default=None, description="Drone information")
    video_url: str | None = Field(default=None, description="Video source URL")
    restored_url: str | None = Field(default=None, description="Restored video source URL")
    result_url: str | None = Field(default=None, description="Result video source URL")



class DetailsResponse(BaseModel):
    original_url: str | None= Field(default=None, description="Preview video source URL")
    current_url: str | None= Field(default=None, description="Current video source URL")
    


class CCTVStatus(str, Enum):
    ACTIVE="ACTIVE"
    NO_SIGNAL="NO_SIGNAL"
    UNASSIGNED="UNASSIGNED"

class CCTVSlotResponse(BaseModel):
    slot_id: int=Field(ge=1,le=4,description="number of cctv")
    drone_id: str | None=Field(default=None, description="drone id")
    status: CCTVStatus = Field(description="slot status")
    env_img_url: str | None=Field(default=None, description="env_img_url")
    
class CCTVResponse(BaseModel):# 화면 4개 6개 둘다만들건지
    slots: list[CCTVSlotResponse] = Field(min_length=4, max_length=4, 
                                          description="four CCTVs")

class CCTVAssignRequest(BaseModel):
    
    drone_id: str | None=Field(..., min_length=1, description="assigned drone id, unassigned null")
    
