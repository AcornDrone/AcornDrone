from pathlib import Path
from typing import Annotated
from fastapi import APIRouter, Body, Depends, Path as ApiPath, Request, status
from fastapi.templating import Jinja2Templates
from router.deps import require_login
from schema.cctv_schemas import DroneSummary
from schema.drone_schemas import ChangeAreaRequest
from service import drone_service



router = APIRouter(prefix="/api/drones", tags=["drones"], dependencies=[Depends(require_login)])

page_router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory=Path(__file__).resolve().parents[2] / "frontend")


@page_router.get("/location")
def location_page(request: Request):
    return templates.TemplateResponse(request=request, name="location.html")



# 작전지 위치 변경 (확정 API-08) 요청 본문 예: {"area_id": 1}
@router.patch("/{drone_id}", operation_id="API-08", summary="작전지 위치 변경",
              status_code=status.HTTP_200_OK, response_model=DroneSummary,
              responses={404: {"description": "기체 또는 작전지 없음"}})
async def change_area(drone_id: str, request: ChangeAreaRequest):
    return drone_service.change_areas(drone_id, request)