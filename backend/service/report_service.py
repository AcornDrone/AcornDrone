from schema.report_schemas import *


import oracledb

from core.database import DBConnection
from core.config import settings


def get_reports():
    db=None
    board = [select_report(v) for _, v in db]
    return ReportResponse(board=board)

def select_report(value):
    pass


def create_reports(data: CreateReportRequest)->CreateReportResponse:
    pass


def update_reports(data:CreateReportRequest)->CreateReportResponse:
    pass

def delete_reports(data:DeleteReportRequest)->DeleteReportResponse:
    pass

