# 대시보드 컨트롤러

from pathlib import Path

from fastapi import APIRouter, Depends, Request, status
from fastapi.templating import Jinja2Templates
from typing import Annotated

from router.deps import require_login
from service import dashboard_service
from schema.dashboard_schemas import DashboardResponse, GraphResponse, UsageResponse, DashboardErrorResponse

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


router = APIRouter(prefix="/api/dashboard", tags=["dashboard"],
                   dependencies=[Depends(require_login)],
                   responses={401: {"model": DashboardErrorResponse,
                                    "description": "인증 실패"}})

# 화면(html)용 라우터: 데이터 API와 달리 주소 앞에 /api가 붙지 않는다
page_router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory=Path(__file__).resolve().parents[2] / "frontend")

# 메인 화면 조회
@router.get("/main/{drone_id}", operation_id="API-04", summary="메인 화면 조회",
            status_code=status.HTTP_200_OK, response_model=DashboardResponse,
            responses={404: {"model":DashboardErrorResponse,
                             "description": "Drone not found"}},
            openapi_extra={"x-requirement_ids": "user_dashboard_01"})
def get_dashboard(drone_id: str):
    return dashboard_service.get_dashboard(drone_id)

# 시간별 탐지 상세 그래프
@router.get("/graph/{drone_id}", operation_id="API-05", summary="시간별 탐지 상세 그래프", 
            status_code=status.HTTP_200_OK, response_model=GraphResponse,
            responses={404: {"model":DashboardErrorResponse,
                             "description": "Graph not found"}},
            openapi_extra={"x-requirement_ids": "user_dashboard_03"})
def get_graph(drone_id: str):
    return dashboard_service.get_graph(drone_id)

# 기체 사용 현황
@router.get("/usage", operation_id="API-06", summary="기체 사용 현황", 
            status_code=status.HTTP_200_OK, response_model=UsageResponse,
            openapi_extra={"x-requirement_ids": "user_dashboard_04"})
def get_active_count():
    return dashboard_service.get_active_count()


# 대시보드 화면(html). 주소창으로 열 때는 토큰이 없으므로 로그인 확인을 걸지 않는다
@page_router.get("/dashboard")
def dashboard_page(request: Request):
    return templates.TemplateResponse(request=request, name="dashboard.html")
