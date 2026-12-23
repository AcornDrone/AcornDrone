from schema.report_schemas import *


import oracledb

from core.database import DBConnection
from core.config import settings
from datetime import datetime


def get_reports():
    
    board = []
    
    return ReportResponse(board=board)

def select_report(report_id):
    
    return ReportSummary(
        board_id=report_id,
        member_no=None,
        title=None,
        content=None,
        reg_dt=None,
    )


def create_reports(data: CreateReportRequest, member_no)->CreateReportResponse:
    return CreateReportResponse(success=True, message="success create")

def update_reports(report_id, data:UpdateReportRequest, member_no)->UpdateReportResponse:
    return UpdateReportResponse(success=True, message="success update")

def delete_reports(report_id, member_no)->DeleteReportResponse:
    return DeleteReportResponse(success=True, message="success_delete", del_yn=True)

