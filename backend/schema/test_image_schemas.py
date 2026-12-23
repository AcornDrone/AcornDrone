from pydantic import BaseModel, Field


class TestImageResponse(BaseModel):
    drone_id: str = Field(description="Drone ID")
    orig_img_url: str = Field(description="Test image URL")
    
class TestImageRequest(BaseModel):
    drone_id: str = Field(description="Drone ID")
    result_img_url: str = Field(description="Test image URL")
    label: str = Field(description="Label for the test image")
    bounding_box: dict = Field(description="Bounding box coordinates for the test image")
    weather: str = Field(description="Weather condition during the test image capture")