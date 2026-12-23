# 공지사항 컨트롤러

from fastapi import APIRouter
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/notices", tags=["notices"])

@router.get("", operation_id="API-18", summary="공지 목록 조회", response_model=None,
            responses={404: {"description": "Notices not found"}},
            openapi_extra={"notice_ids": "user_notice_01"})
async def get_notices():
    pass

@router.get("/{notice_id}", operation_id="API-19", summary="공지 상세 조회", response_model=None,
            responses={404: {"description": "Notice not found"}},
            openapi_extra={"notice_ids": "user_notice_02"})
async def get_notice(notice_id: int):
    pass