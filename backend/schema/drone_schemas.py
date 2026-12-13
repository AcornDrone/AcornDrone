

DRONS = [
  {
    "drone_id": "DRONE-01",
    "sector": "A-01 구역",
    "status": "운용 중",
    "battery": "86%",
    "alt": "110m",
    "videoSrc": ""
  },
  {
    "drone_id": "DRONE-02",
    "sector": "B-04 구역",
    "status": "운용 중",
    "battery": "78%",
    "alt": "120m",
    "videoSrc": ""
  },
  {
    "drone_id": "DRONE-03",
    "sector": "C-02 구역",
    "status": "대기 중",
    "battery": "94%",
    "alt": "0m",
    "videoSrc": ""
  }
]

from pydantic import BaseModel, Field


# example 작성?
class Drone(BaseModel):
    drone_id: str = Field(description="Drone ID", examples=["DRONE-01"])
    sector: str = Field(description="Sector information")
    status: str = Field(description="Operational status")
    battery: int = Field(ge=0, le=100,description="Battery level")
    altitude: int = Field(description="Altitude")
    is_active: bool = Field(description="Whether the drone is active or not")
   