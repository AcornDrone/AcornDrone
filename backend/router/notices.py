# 공지사항 컨트롤러
from router.deps import require_login
from fastapi import APIRouter, Depends
import logging
from schema.notices_schemas import NoticeSummary, NoticesResponse
from service import notice_service
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/notices", tags=["notices"], dependencies=[Depends(require_login)])

@router.get("", operation_id="API-13", summary="공지사항 목록 조회", response_model=NoticesResponse,
            responses={404: {"description": "Notices not found"}},
            openapi_extra={"notice_ids": "user_notice_01"})
async def get_notices():
    return notice_service.get_notices()

@router.get("/{notice_id}", operation_id="API-14", summary="공지사항 상세 조회", response_model=NoticeSummary,
            responses={404: {"description": "공지사항 없음"}},
            openapi_extra={"notice_ids": "user_notice_02"})
async def select_notice(notice_id: int):
    return notice_service.select_notice(notice_id)