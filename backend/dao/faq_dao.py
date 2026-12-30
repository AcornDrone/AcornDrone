from . import one, page_query


class FAQDAO:
    # board 테이블에서 보고, 공지, FAQ를 구분하는 값
    BOARD_TYPE = "FAQ"

    @staticmethod
    def get_faqs(conn, page, page_size):
        """FAQ 목록을 최신순으로 한 페이지만 조회. items, total, page, page_size를 돌려준다"""
        sql = """
            SELECT b.board_id, b.title, b.reg_dt
            FROM board b
            WHERE b.board_type = :board_type AND b.del_yn = 'N'
        """
        return page_query(
            conn,
            sql,
            "b.reg_dt DESC, b.board_id DESC",
            {"board_type": FAQDAO.BOARD_TYPE},
            page,
            page_size,
        )

    @staticmethod
    def select_faq(conn, faq_id):
        """FAQ 하나를 조회. 없으면 None"""
        sql = """
            SELECT b.board_id, b.title, b.content, b.reg_dt
            FROM board b
            WHERE b.board_id = :faq_id
              AND b.board_type = :board_type
              AND b.del_yn = 'N'
        """
        return one(conn, sql, faq_id=faq_id, board_type=FAQDAO.BOARD_TYPE)
