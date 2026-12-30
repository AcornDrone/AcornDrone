from . import execute, one, page_query


class FAQDAO:
    # board 테이블에서 보고, 공지, FAQ를 구분하는 값 (DB CHECK: report, notice, faq)
    BOARD_TYPE = "faq"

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

    @staticmethod
    def create_faq(conn, member_no, title, content):
        """FAQ 등록. 넣은 행 수를 돌려준다"""
        sql = """
            INSERT INTO board (member_no, board_type, title, content)
            VALUES (:member_no, :board_type, :title, :content)
        """
        return execute(
            conn,
            sql,
            member_no=member_no,
            board_type=FAQDAO.BOARD_TYPE,
            title=title,
            content=content,
        )

    @staticmethod
    def update_faq(conn, faq_id, title, content):
        """FAQ 수정. 바뀐 행 수를 돌려준다"""
        sql = """
            UPDATE board
            SET title = :title,
                content = :content,
                mod_dt = SYSDATE
            WHERE board_id = :faq_id
              AND board_type = :board_type
              AND del_yn = 'N'
        """
        return execute(
            conn,
            sql,
            title=title,
            content=content,
            faq_id=faq_id,
            board_type=FAQDAO.BOARD_TYPE,
        )

    @staticmethod
    def delete_faq(conn, faq_id):
        """FAQ 논리 삭제. 바뀐 행 수를 돌려준다"""
        sql = """
            UPDATE board
            SET del_yn = 'Y'
            WHERE board_id = :faq_id
              AND board_type = :board_type
              AND del_yn = 'N'
        """
        return execute(
            conn,
            sql,
            faq_id=faq_id,
            board_type=FAQDAO.BOARD_TYPE,
        )
