from pydantic import BaseModel, Field



class Drone(BaseModel):
    drone_id: str = Field(description="Drone ID", examples=["DRONE-01"])
    sector: str |None = Field(description="Sector information")
    status: str = Field(description="Operational status")
    battery: int | None = Field(ge=0, le=100,description="Battery level")
    altitude: int | None = Field(description="Altitude")
    
class DroneDetailResponse(BaseModel):
  drone: Drone = Field(description="Drone information")
  env_img_url: str | None=Field(description="input image url")
  restored_url: str | None=Field(description="restored image url")
  result_url: str | None=Field(description="result image url")
  