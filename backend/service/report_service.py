from schema.report_schemas import *


import oracledb

from core.database import DBConnection
from core.config import settings
from datetime import datetime


def get_reports():
    db=None
    board = [select_report(v) for _, v in db]
    return ReportResponse(board=board)

def select_report(db):
    return ReportSummary(
        board_id=db.board_id,
        member_no=db.member_no,
        board_type=db.board_type,
        title=db.title,
        content=db.content,
        reg_dt=db.reg_dt,
        mod_dt=db.mod_dt,
    )


def create_reports(data: CreateReportRequest, member_no)->CreateReportResponse:
    return CreateReportResponse(success=True, message="success create")

def update_reports(report_id, data:UpdateReportRequest, member_no)->UpdateReportResponse:
    return UpdateReportResponse(success=True, message="success update")

def delete_reports(report_id, member_no)->DeleteReportResponse:
    return DeleteReportResponse(success=True, message="success_delete", del_yn=True)

