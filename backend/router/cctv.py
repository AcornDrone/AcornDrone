from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
from router.deps import require_login
from schema.cctv_schemas import CCTVResponse

from service import cctv_service

router = APIRouter(prefix="/api/cctv", tags=["cctv"], dependencies=[Depends(require_login)])

# 화면(html)용 라우터: 데이터 API와 달리 주소 앞에 /api가 붙지 않는다
page_router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory=Path(__file__).resolve().parents[2] / "frontend")


# CCTV 화면 목록 조회
@router.get("", operation_id="API-07", summary="CCTV 화면 목록", response_model=CCTVResponse,
            openapi_extra={"cctv_ids": ["user_cctv_01", "user_move_01"]})
def get_cctvs():
    """
    CCTV 화면 목록 조회
    """
    return cctv_service.get_cctvs()


# CCTV 화면(html). 주소창으로 열 때는 토큰이 없으므로 로그인 확인을 걸지 않는다
@page_router.get("/cctv")
def cctv_page(request: Request):
    return templates.TemplateResponse(request=request, name="cctv.html")
