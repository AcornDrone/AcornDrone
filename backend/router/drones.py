from typing import Annotated
from fastapi import APIRouter, Body, Depends, Path, status
from router.deps import require_login
from schema.cctv_schemas import DroneSummary
from service import drone_service
router = APIRouter(prefix="/api/drones", tags=["drones"], dependencies=[Depends(require_login)])



# 작전지 위치 변경 (확정 API-08) 요청 본문 예: {"area_id": 1}
@router.patch("/{drone_id}", operation_id="API-08", summary="작전지 위치 변경",
              status_code=status.HTTP_200_OK, response_model=DroneSummary,
              responses={404: {"description": "기체 또는 작전지 없음"}})
async def change_area(drone_id: Annotated[str, Path(max_length=16, description="기체 ID")],
                      area_id: Annotated[int, Body(embed=True, ge=1, le=999, description="변경할 작전지 번호")]):
    return drone_service.change_areas(drone_id, area_id)