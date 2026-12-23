"""API-14~17. 서비스에서 검증하고 저장한 파일 정보만 전달한다."""

from ._board import BoardDAO
from ._db import execute


class ReportDAO(BoardDAO):  # (가칭)
    kind = "작전 상황 보고"
    columns = """b.board_id AS id,b.title,b.content,b.member_no AS author,
        (SELECT MAX(a.file_path) KEEP (DENSE_RANK LAST ORDER BY a.reg_dt,a.file_id)
         FROM attachment a WHERE a.board_id=b.board_id) AS attachment"""

    @staticmethod
    def _attach(conn, bid, attachment):
        if attachment["file_type"] not in ("image", "video"):
            raise ValueError("첨부파일은 image 또는 video만 허용됩니다.")
        execute(
            conn,
            """INSERT INTO attachment(file_id,board_id,file_path,file_type)
            VALUES(:fid,:bid,:path_value,:ftype)""",
            fid=attachment["file_id"],
            bid=bid,
            path_value=attachment["file_path"],
            ftype=attachment["file_type"],
        )

    def insert(self, conn, member_no, title, content, attachment=None):
        bid = self._insert(conn, member_no, title, content)
        if attachment is not None:
            self._attach(conn, bid, attachment)
        return self.find_by_id(conn, bid)

    def update(
        self,
        conn,
        report_id,
        member_no,
        title=None,
        content=None,
        attachment=None,
        remove_attachment=False,
    ):
        if not member_no:
            raise ValueError("로그인 군번이 필요합니다.")
        if remove_attachment and attachment is not None:
            raise ValueError("첨부 교체와 삭제를 동시에 요청할 수 없습니다.")
        if title is content is attachment is None and not remove_attachment:
            raise ValueError("수정할 값이 없습니다.")
        if not self._update(conn, report_id, title, content, author=member_no):
            return None
        if remove_attachment or attachment is not None:
            execute(conn, "DELETE FROM attachment WHERE board_id=:bid", bid=report_id)
        if attachment is not None:
            self._attach(conn, report_id, attachment)
        return self.find_by_id(conn, report_id)

    def delete_by_id(self, conn, report_id, member_no):
        if not member_no:
            raise ValueError("로그인 군번이 필요합니다.")
        return self._update(conn, report_id, None, None, author=member_no, delete=True)

    do_retrieve = BoardDAO.find_page
    do_select_one = BoardDAO.find_by_id
    do_save, do_update, do_delete = insert, update, delete_by_id
