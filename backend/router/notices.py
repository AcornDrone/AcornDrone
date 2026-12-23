# 공지사항 컨트롤러
from router.deps import require_login
from fastapi import APIRouter, Depends
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/notices", tags=["notices"], dependencies=[Depends(require_login)])

@router.get("/main", operation_id="API-13", summary="공지사항 목록 조회", response_model=None,
            responses={404: {"description": "Notices not found"}},
            openapi_extra={"notice_ids": "user_notice_01"})
async def get_notices():
    pass

@router.get("/{notice_id}", operation_id="API-14", summary="공지사항 상세 조회", response_model=None,
            responses={404: {"description": "공지사항 없음"}},
            openapi_extra={"notice_ids": "user_notice_02"})
async def get_notice(notice_id: int):
    pass