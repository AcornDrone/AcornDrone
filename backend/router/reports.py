# 작전 상황 보고 컨트롤러

from fastapi import APIRouter, Depends
from router.deps import require_login
from service import report_service
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/reports", tags=["reports"], dependencies=[Depends(require_login)])

@router.get("/main", operation_id="API-09", summary="보고서 목록 조회", response_model=None,
            responses={404: {"description": "Reports not found"}},
            openapi_extra={"report_ids": ["user_report_01","admin_report_01"]})
async def get_reports():
    return report_service.get_reports()

@router.post("/main", operation_id="API-10", summary="보고서 등록", response_model=None,
             responses={404: {"description": "기체 없음"}},
            openapi_extra={"report_ids": ["user_report_02","admin_report_02"]})
async def create_report():
    pass

@router.patch("/{report_id}", operation_id="API-11", summary="보고서 수정", response_model=None,
              responses={403: {"description": "작성자 아님"}, 404: {"description": "보고서 없음"}},
            openapi_extra={"report_ids": ["user_report_03","admin_report_03"]})
async def update_report(report_id: int):
    pass

@router.delete("/{report_id}", operation_id="API-12", summary="보고서 삭제", response_model=None,
              responses={403: {"description": "권한 없음"}, 404: {"description": "보고서 없음"}},
            openapi_extra={"report_ids": ["user_report_04","admin_report_04"]})
async def delete_report(report_id: int):
    pass