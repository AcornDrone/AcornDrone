# 대시보드 컨트롤러

from fastapi import APIRouter

from service import dashboard_service
from schema.dashboard_schemas import DashboardResponse, GraphResponse, UsageResponse
from schema.drone_schemas import Drone

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])



# 대시보드 조회
@router.get("/main/{drone_id}", operation_id="API-06", summary="dashboard", response_model=DashboardResponse,
            responses={404: {"description": "Drone not found"}},
            openapi_extra={"board_ids": "user_dashboard_01"})
async def get_dashboard(drone_id: str):
    return dashboard_service.get_dashboard(drone_id)

#드론 상태 조회
@router.get("/status/{drone_id}", operation_id="API-07", summary="drone status", response_model=Drone,
            responses={404: {"description": "Drone not found"}},
            openapi_extra={"board_ids": "user_dashboard_02"})
async def get_status(drone_id: str):
    return dashboard_service.get_drone_status(drone_id)

# 탐지 그래프 데이터 조회
@router.get("/graph/{drone_id}", operation_id="API-08", summary="dashboard", response_model=GraphResponse,
            openapi_extra={"board_ids": "user_dashboard_03"})
async def get_graph(drone_id: str):
    return dashboard_service.get_graph(drone_id)

# 사용중인 기체 조회
@router.get("/usage", operation_id="API-09", summary="dashboard", response_model=UsageResponse,
            openapi_extra={"board_ids": "user_dashboard_04"})
async def get_active_count():
    return dashboard_service.get_active_count()


