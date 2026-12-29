from schema.faqs_schemas import FAQResponse, FAQDetail
from dao.faq_dao import FAQDAO
import oracledb
from fastapi import HTTPException

from core.database import DBConnection

PAGE_SIZE=10

def get_faqs(page: int)->FAQResponse:
    try:
        with DBConnection.get_connection() as conn:
            faqs = FAQDAO.get_faqs(conn, page, PAGE_SIZE)

            return FAQResponse(
                    board=faqs["items"],
                    total=faqs["total"],
                    page=faqs["page"],
                    page_size=faqs["page_size"]
                )
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")


def select_faq(faq_id: int)->FAQDetail:
    try:
        with DBConnection.get_connection() as conn:
            faq = FAQDAO.select_faq(conn, faq_id)
            if faq is None:
                raise HTTPException(status_code=404, detail="FAQ가 존재하지 않습니다.")

            return FAQDetail(
                    board_id=faq["board_id"],
                    title=faq["title"],
                    content=faq["content"],
                    reg_dt=faq["reg_dt"]
                )
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")
