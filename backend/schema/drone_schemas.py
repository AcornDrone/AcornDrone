from pydantic import BaseModel, Field



class Drone(BaseModel):
    drone_id: str = Field(description="Drone ID", examples=["DRONE-01"])
    status: str = Field(description="Operational status")
    drone_name: str = Field(description="Drone name")

    

class DroneDetailResponse(BaseModel):
  drone: Drone = Field(description="Drone information")
  sector: str |None = Field(description="Sector information")
  env_img_url: str | None=Field(description="input image url")
  restored_url: str | None=Field(description="restored image url")
  result_url: str | None=Field(description="result image url")
  