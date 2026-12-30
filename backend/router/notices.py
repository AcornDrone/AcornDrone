# 공지사항 컨트롤러

from pathlib import Path

from fastapi import APIRouter, Depends, Query, Request
from fastapi.templating import Jinja2Templates
from router.deps import require_login
from service import notice_service

from schema.notices_schemas import NoticesResponse, NoticeDetail

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/notices", tags=["notices"], dependencies=[Depends(require_login)])

page_router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory=Path(__file__).resolve().parents[2] / "frontend")


@page_router.get("/notices")
def notices_page(request: Request):
    return templates.TemplateResponse(request=request, name="notices.html")

@router.get("", operation_id="API-14", summary="공지사항 목록 조회", response_model=NoticesResponse,
            openapi_extra={"notice_ids": "user_notice_01"})
def get_notices(page: int=Query(1,ge=1)):
    return notice_service.get_notices(page)

@router.get("/{notice_id}", operation_id="API-15", summary="공지사항 상세 조회", response_model=NoticeDetail,
            responses={404: {"description": "공지사항 없음"}},
            openapi_extra={"notice_ids": "user_notice_02"})
def select_notice(notice_id: int):
    return notice_service.select_notice(notice_id)
