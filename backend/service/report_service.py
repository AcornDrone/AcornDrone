from schema.report_schemas import *
from dao.report_dao import ReportDAO
import oracledb
from fastapi import HTTPException

from core.database import DBConnection
from core.config import settings
from datetime import datetime
from router.deps import require_login, CurrentMember

def get_reports(page: int)->ReportResponse:
    
    
    
    
    return ReportResponse(
        board=None,
        total=None,
        page=None,
        page_size=None
    )
    
def create_report(data: CreateReportRequest, member_no: CurrentMember)->CreateReportResponse:
    
    
    return CreateReportResponse(
        title=None, drone_id=None, content=None
        
        
    )
    
    
def select_report(report_id)->ReportDetail:
    
    return ReportDetail(
        board_id=report_id, 
        drone_id=None, 
        drone_name=None,
        title=None,
        content=None,
        member_no=None,
        reg_dt=None,
        mod_dt=None,
    )
    
def update_report(report_id, data: UpdateReportRequest, member_no: CurrentMember)->UpdateReportResponse:
    
    return UpdateReportResponse(
        title=None, drone_id=None, content=None
        
        
    )
    
    
def delete_report(report_id, member_no: CurrentMember) -> DeleteReportResponse:
    
    return DeleteReportResponse(
        success=True, message="success delete report", del_yn=True
        
    )
    
