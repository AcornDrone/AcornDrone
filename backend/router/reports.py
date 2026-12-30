# 작전 상황 보고 컨트롤러

from pathlib import Path

from fastapi import APIRouter, Depends, Query, Request
from fastapi.templating import Jinja2Templates
from router.deps import require_login, CurrentMember
from service import report_service

from schema.report_schemas import *

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/reports", tags=["reports"], dependencies=[Depends(require_login)])

page_router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory=Path(__file__).resolve().parents[2] / "frontend")


@page_router.get("/reports")
def reports_page(request: Request):
    return templates.TemplateResponse(request=request, name="reports.html")

@router.get("", operation_id="API-09", summary="보고서 목록 조회", response_model=ReportResponse,
            responses={404: {"description": "Reports not found"}},
            openapi_extra={"report_ids": ["user_report_01","admin_report_01"]})
def get_reports(page: int=Query(1,ge=1)):
    return report_service.get_reports(page)

@router.post("",operation_id="API-10", summary="작전 보고 작성", response_model=CreateReportResponse,
             responses={404: {"description": "Reports not found"}},
            openapi_extra={"report_ids": ["user_report_02","admin_report_02"]})
def create_report(data:CreateReportRequest, member_no: CurrentMember):
    return report_service.create_report(data, member_no)

@router.get("/{report_id}", operation_id="API-11", summary="작전 상세 조회", response_model=ReportDetail,
            responses={404: {"description": "Reports not found"}},
            openapi_extra={"report_ids": ["user_report_01","admin_report_01"]})
def select_report(report_id: int):
    return report_service.select_report(report_id)


@router.patch("/{report_id}",operation_id="API-12", summary="작전 보고 수정", response_model=UpdateReportResponse,
              responses={403: {"description": "Forbidden"},
                         404: {"description": "Reports not found"}},
            openapi_extra={"report_ids": ["user_report_04","admin_report_04"]})
def update_report(report_id: int, data: UpdateReportRequest, member_no: CurrentMember):
    return report_service.update_report(report_id, data, member_no)

@router.delete("/{report_id}",operation_id="API-13", summary="작전 보고 삭제", response_model=DeleteReportResponse,
              responses={404: {"description": "Reports not found"}},
            openapi_extra={"report_ids": ["user_report_05","admin_report_05"]})
def delete_report(report_id: int, member_no: CurrentMember):
    return report_service.delete_report(report_id, member_no)