# 대시보드 컨트롤러

from fastapi import APIRouter, Depends, Path, status
from typing import Annotated

from router.deps import require_login
from service import dashboard_service
from schema.dashboard_schemas import DashboardResponse, GraphPoint, GraphResponse, UsageResponse, DashboardErrorResponse
from schema.drone_schemas import Drone

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


router = APIRouter(prefix="/api/dashboard", tags=["dashboard"],
                   dependencies=[Depends(require_login)],
                   responses={401: {"model": DashboardErrorResponse,
                                    "description": "인증 실패"}})

# 메인 화면 조회
@router.get("/main/{drone_id}", operation_id="API-04", summary="대시보드 조회",
            status_code=status.HTTP_200_OK, response_model=DashboardResponse,
            responses={404: {"model":DashboardErrorResponse,
                             "description": "Drone not found"}},
            openapi_extra={"x-requirement_ids": "user_dashboard_01"})
async def get_dashboard(drone_id: str):
    return dashboard_service.get_dashboard(drone_id)

# 시간별 탐지 상세 그래프
@router.get("/graph/{drone_id}", operation_id="API-05", summary="시간별 탐지 상세 그래프 조회", 
            status_code=status.HTTP_200_OK, response_model=GraphResponse,
            responses={404: {"model":DashboardErrorResponse,
                             "description": "Graph not found"}},
            openapi_extra={"x-requirement_ids": "user_dashboard_03"})
async def get_graph(drone_id: str):
    return dashboard_service.get_graph(drone_id)

# 기체 사용 현황
@router.get("/usage", operation_id="API-06", summary="기체 사용 현황", 
            status_code=status.HTTP_200_OK, response_model=UsageResponse,
            openapi_extra={"x-requirement_ids": "user_dashboard_04"})
async def get_active_count():
    return dashboard_service.get_active_count()