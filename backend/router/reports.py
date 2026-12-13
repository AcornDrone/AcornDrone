# 작전 상황 보고 컨트롤러

from fastapi import APIRouter


import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/reports", tags=["reports"])

@router.get("",operation_id="API-14", summary="reports", response_model=None,
            responses={404: {"description": "Reports not found"}},
            openapi_extra={"report_ids": ["user_report_01","admin_report_01"]})
async def get_reports():
    pass

@router.post("",operation_id="API-15", summary="reports", response_model=None,
             responses={404: {"description": "Reports not found"}},
            openapi_extra={"report_ids": ["user_report_02","admin_report_02"]})
async def create_report():
    pass

@router.patch("/{report_id}",operation_id="API-16", summary="reports", response_model=None,
              responses={404: {"description": "Reports not found"}},
            openapi_extra={"report_ids": ["user_report_03","admin_report_03"]})
async def update_report():
    pass

@router.delete("/{report_id}",operation_id="API-17", summary="reports", response_model=None,
              responses={404: {"description": "Reports not found"}},
            openapi_extra={"report_ids": ["user_report_04","admin_report_04"]})
async def delete_report():
    pass
