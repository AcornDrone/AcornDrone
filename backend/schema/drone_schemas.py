
from pydantic import BaseModel, Field

class ChangeAreaRequest(BaseModel):
    area_id: int = Field(ge=1,le=999,description="변경할 작전지 번호")