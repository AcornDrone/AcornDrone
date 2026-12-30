from schema.report_schemas import *
from dao.report_dao import ReportDAO
import oracledb
from fastapi import HTTPException

from core.database import DBConnection

from dao.dashboard_dao import DashboardDAO

PAGE_SIZE=10

def get_reports(page: int)->ReportResponse:
    try:
        with DBConnection.get_connection() as conn:
            reports = ReportDAO.get_reports(conn, page, PAGE_SIZE)

            return ReportResponse(
                    board=reports["items"],
                    total=reports["total"],
                    page=reports["page"],
                    page_size=reports["page_size"]
                    )
    
        
    
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")
    
    
        
def create_report(data: CreateReportRequest, member_no: str) -> CreateReportResponse:
    try:
        with DBConnection.get_connection() as conn:
            if DashboardDAO.select_main_drone(conn, data.drone_id) is None:
                raise HTTPException(status_code=404, detail="기체를 찾을 수 없습니다.")

            new_board_id = ReportDAO.create_report(conn, member_no, data.title, data.drone_id, data.content)
            if new_board_id is None:
                conn.rollback()
                raise HTTPException(status_code=503, detail="보고서 등록에 실패했습니다.")
            
            conn.commit()
            return CreateReportResponse(success=True, message="보고서 등록 성공", board_id=new_board_id)
        
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")
        
    
    
    
    
def select_report(report_id)->ReportDetail:
    try:
        with DBConnection.get_connection() as conn:
            report = ReportDAO.select_report(conn, report_id)
            if report == None:
                raise HTTPException(status_code=404, detail="보고서가 존재하지 않습니다.")
            
            return ReportDetail(
                    board_id=report_id, 
                    drone_id=report["drone_id"], 
                    drone_name=report["drone_name"],
                    title=report["title"],
                    content=report["content"],
                    member_no=report["member_no"],
                    reg_dt=report["reg_dt"],
                    mod_dt=report["mod_dt"],
                )
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")
    
    
    
def update_report(report_id, data: UpdateReportRequest, member_no: str)->UpdateReportResponse:
    try:
        with DBConnection.get_connection() as conn:
            report = ReportDAO.select_report(conn, report_id)
            if report is None:
                raise HTTPException(status_code=404, detail="보고서가 존재하지 않습니다.")
            
            if report["member_no"] != member_no:
                raise HTTPException(status_code=403, detail="본인이 작성한 보고서만 수정할 수 있습니다.")
            
            if DashboardDAO.select_main_drone(conn, data.drone_id) is None:
                raise HTTPException(status_code=404, detail="기체를 찾을 수 없습니다.")
                        
            
            updated = ReportDAO.update_report(conn, report_id, data.title, data.drone_id, data.content)
            if updated != 1:
                conn.rollback()
                raise HTTPException(status_code=503, detail="보고서 수정에 실패했습니다.")
                        
            conn.commit()
            return UpdateReportResponse(success=True, message="보고서 수정에 성공했습니다.")
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")
    
    
    
def delete_report(report_id, member_no: str) -> DeleteReportResponse:
    try:
        with DBConnection.get_connection() as conn:
            report = ReportDAO.select_report(conn, report_id)
            if report is None:
                raise HTTPException(status_code=404, detail="보고서가 존재하지 않습니다.")
            
            if report["member_no"] != member_no:
                raise HTTPException(status_code=403, detail="본인이 작성한 보고서만 수정할 수 있습니다.")
                               
            
            deleted = ReportDAO.delete_report(conn, report_id)
            if deleted != 1:
                conn.rollback()
                raise HTTPException(status_code=503, detail="보고서 삭제에 실패했습니다.")
                        
            conn.commit()
            return DeleteReportResponse(success=True, message="보고서 삭제 성공", del_yn=True)
                
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")
    
# delete -> report x 404-> member_no x 403 ->delete