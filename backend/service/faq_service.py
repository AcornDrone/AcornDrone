from schema.faqs_schemas import FAQResponse, FAQSummary


import oracledb

from core.database import DBConnection
from core.config import settings
from datetime import datetime

def get_faqs()-> FAQResponse:
    # with DBConnection.get_connection() as conn:
    board=[]
    
    return FAQResponse(board=board)
    
def select_faq(faq_id)->FAQSummary:
    return FAQSummary(
        board_id=faq_id,
        member_no=None,
        title=None,
        content=None,
        reg_dt=None
    )
