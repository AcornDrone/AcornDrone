from schema.notices_schemas import NoticesResponse, NoticeDetail
from dao.notice_dao import NoticeDAO
import oracledb
from fastapi import HTTPException

from core.database import DBConnection

PAGE_SIZE=10

def get_notices(page: int)->NoticesResponse:
    try:
        with DBConnection.get_connection() as conn:
            notices = NoticeDAO.get_notices(conn, page, PAGE_SIZE)

            return NoticesResponse(
                    board=notices["items"],
                    total=notices["total"],
                    page=notices["page"],
                    page_size=notices["page_size"]
                )
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


def select_notice(notice_id: int)->NoticeDetail:
    try:
        with DBConnection.get_connection() as conn:
            notice = NoticeDAO.select_notice(conn, notice_id)
            if notice is None:
                raise HTTPException(status_code=404, detail="공지사항이 존재하지 않습니다.")

            return NoticeDetail(
                    board_id=notice["board_id"],
                    title=notice["title"],
                    content=notice["content"],
                    reg_dt=notice["reg_dt"]
                )
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")
