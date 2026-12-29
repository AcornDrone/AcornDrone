"""세 게시판의 공통 SQL. 공개 메서드는 게시판 종류를 고정한다."""

from . import execute, one, page_query


class ReportDAO:
    # board 테이블에서 보고, 공지, FAQ를 구분하는 값
    BOARD_TYPE = "작전 상황 보고"

    @staticmethod
    def create_report(conn, member_no, title, drone_id, content):
        """보고서 등록. 넣은 행 수를 돌려준다"""
        sql = """
            INSERT INTO board (member_no, board_type, title, drone_id, content)
            VALUES (:member_no, :board_type, :title, HAXTORAW(:drone_id), :content)
        """
        return execute(
            conn,
            sql,
            member_no=member_no,
            board_type=ReportDAO.BOARD_TYPE,
            title=title,
            drone_id=drone_id,
            content=content,
        )

    @staticmethod
    def get_reports(conn, page, page_size):
        """보고서 목록을 최신순으로 한 페이지만 조회. items, total, page, page_size를 돌려준다"""
        sql = """
            SELECT b.board_id, b.title, b.drone_id, b.member_no, b.reg_dt
            FROM board b
            WHERE b.board_type = :board_type AND b.del_yn = 'N'
        """
        return page_query(
            conn,
            sql,
            "b.reg_dt DESC, b.board_id DESC",
            {"board_type": ReportDAO.BOARD_TYPE},
            page,
            page_size,
        )

    @staticmethod
    def select_report(conn, report_id):
        """보고서 하나를 기체 이름과 함께 조회. 없으면 None"""
        sql = """
            SELECT b.board_id, b.drone_id, d.drone_name, b.title, b.content,
                   b.member_no, b.reg_dt, b.mod_dt
            FROM board b
            LEFT JOIN drone d
            ON d.drone_id = b.drone_id
            WHERE b.board_id = :report_id
              AND b.board_type = :board_type
              AND b.del_yn = 'N'
        """
        return one(conn, sql, report_id=report_id, board_type=ReportDAO.BOARD_TYPE)

    @staticmethod
    def update_report(conn, report_id, title, drone_id, content):
        """보고서 수정. 바뀐 행 수를 돌려준다"""
        sql = """
            UPDATE board
            SET title = :title,
                drone_id = HAXTORAW(:drone_id),
                content = :content,
                mod_dt = SYSDATE
            WHERE board_id = :report_id
              AND board_type = :board_type
              AND del_yn = 'N'
        """
        return execute(
            conn,
            sql,
            title=title,
            drone_id=drone_id,
            content=content,
            report_id=report_id,
            board_type=ReportDAO.BOARD_TYPE,
        )

    @staticmethod
    def delete_report(conn, report_id):
        """보고서 삭제. 실제로 지우지 않고 del_yn을 Y로 바꾼 뒤 바뀐 행 수를 돌려준다"""
        sql = """
            UPDATE board
            SET del_yn = 'Y'
            WHERE board_id = :report_id
              AND board_type = :board_type
              AND del_yn = 'N'
        """
        return execute(conn, sql, report_id=report_id, board_type=ReportDAO.BOARD_TYPE)

