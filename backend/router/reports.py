# 작전 상황 보고 컨트롤러

from fastapi import APIRouter, Depends
from router.deps import require_login
from service import report_service

from schema.report_schemas import *


import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/reports", tags=["reports"], dependencies=[Depends(require_login)])

@router.get("/main", operation_id="API-09", summary="보고서 목록 조회", response_model=ReportResponse,
            responses={404: {"description": "Reports not found"}},
            openapi_extra={"report_ids": ["user_report_01","admin_report_01"]})
async def get_reports():
    return report_service.get_reports()

@router.post("/{report_id}/create",operation_id="API-10", summary="작전 보고 작성", response_model=CreateReportResponse,
             responses={404: {"description": "Reports not found"}},
            openapi_extra={"report_ids": ["user_report_02","admin_report_02"]})
async def create_report(data:CreateReportRequest):
    return report_service.create_reports(data)

@router.patch("/{report_id}/update",operation_id="API-11", summary="작전 보고 수정", response_model=CreateReportResponse,
              responses={404: {"description": "Reports not found"}},
            openapi_extra={"report_ids": ["user_report_03","admin_report_03"]})
async def update_report(data: CreateReportRequest):
    return report_service.update_reports(data)

@router.delete("/{report_id}/delete",operation_id="API-12", summary="작전 보고 삭제", response_model=DeleteReportResponse,
              responses={404: {"description": "Reports not found"}},
            openapi_extra={"report_ids": ["user_report_04","admin_report_04"]})
async def delete_report(data: DeleteReportRequest):
    return report_service.delete_reports(data)