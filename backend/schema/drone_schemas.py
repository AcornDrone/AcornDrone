from schema.cctv_schemas import AreaSummary, DroneSummary
# cctv_schemas에 AreaSummary, DroneSummary가 있어서 굳이 만들지 않아도 될 것 같다.
from pydantic import BaseModel, Field

class ChangeAreaRequest(BaseModel):
    area_id: int = Field(ge=1,le=999,description="변경할 작전지 번호")