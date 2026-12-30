
from pydantic import BaseModel, Field

class ChangeAreaRequest(BaseModel):
    area_id: int = Field(ge=0,le=999,description="변경할 작전지 번호")