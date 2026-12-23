from schema.notices_schemas import NoticesResponse, NoticeSummary


import oracledb

from core.database import DBConnection
from core.config import settings
from datetime import datetime

def get_notices()-> NoticesResponse:
    # with DBConnection.get_connection() as conn:
    
    board = []
    
    return NoticesResponse(board=board)
    
def select_notice(notice_id)->NoticeSummary:
    return NoticeSummary(
        board_id=notice_id,
        member_no=None,
        title=None,
        content=None,
        reg_dt=None
    )
