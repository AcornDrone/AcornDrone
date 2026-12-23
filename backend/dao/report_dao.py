"""세 게시판의 공통 SQL. 공개 메서드는 게시판 종류를 고정한다."""

import oracledb

from . import execute, one, page_query


class BoardDAO:
    kind: str
    columns = "b.board_id AS id,b.title,b.content"

    @property
    def _select(self):
        return f"""SELECT b.board_id,b.member_no,b.board_type,b.reg_dt,b.mod_dt,{self.columns} FROM board b
            WHERE b.board_type=:kind AND b.del_yn='N'"""

    def find_page(self, conn, page=1, page_size=20):
        return page_query(
            conn, self._select, "b.board_id DESC", {"kind": self.kind}, page, page_size
        )

    def find_by_id(self, conn, board_id):
        return one(
            conn, self._select + " AND b.board_id=:bid", kind=self.kind, bid=board_id
        )

    def _insert(self, conn, member_no, title, content):
        if not title or not content:
            raise ValueError("제목과 내용은 필수입니다.")
        with conn.cursor() as cur:
            new_id = cur.var(int)
            cur.setinputsizes(body=oracledb.DB_TYPE_CLOB)
            cur.execute(
                """INSERT INTO board(member_no,board_type,title,content)
                VALUES(:author,:kind,:title,:body) RETURNING board_id INTO :new_id""",
                {
                    "author": member_no,
                    "kind": self.kind,
                    "title": title,
                    "body": content,
                    "new_id": new_id,
                },
            )
            return int(new_id.getvalue()[0])

    def _update(self, conn, board_id, title, content, *, author=None, delete=False):
        params = {"bid": board_id, "kind": self.kind}
        fields = ["mod_dt=SYSDATE"]
        if delete:
            fields.append("del_yn='Y'")
        if title is not None:
            fields.append("title=:title")
            params["title"] = title
        if content is not None:
            fields.append("content=:body")
            params["body"] = content
        condition = ""
        if author is not None:
            condition = " AND member_no=:author"
            params["author"] = author
        sql = f"""UPDATE board SET {", ".join(fields)}
            WHERE board_id=:bid AND board_type=:kind AND del_yn='N'{condition}"""
        with conn.cursor() as cur:
            if "body" in params:
                cur.setinputsizes(body=oracledb.DB_TYPE_CLOB)
            cur.execute(sql, params)
            return cur.rowcount


class AdminBoard(BoardDAO):  # 관리자 권한은 서비스에서 검증
    def insert(self, conn, member_no, title, content):
        bid = self._insert(conn, member_no, title, content)
        return self.find_by_id(conn, bid)

    def update(self, conn, board_id, title=None, content=None):
        if title is None and content is None:
            raise ValueError("수정할 값이 없습니다.")
        if self._update(conn, board_id, title, content):
            return self.find_by_id(conn, board_id)
        return None

    def delete_by_id(self, conn, board_id):
        return self._update(conn, board_id, None, None, delete=True)


class ReportDAO(BoardDAO):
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


class NoticeDAO(AdminBoard):
    kind = "공지"

    def find_by_id(self, conn, notice_id):
        return super().find_by_id(conn, notice_id)

    def update(self, conn, notice_id, title=None, content=None):
        return super().update(conn, notice_id, title, content)

    def delete_by_id(self, conn, notice_id):
        return super().delete_by_id(conn, notice_id)


class FaqDAO(AdminBoard):
    kind = "FAQ"
    columns = (
        "b.board_id AS id,b.title,b.content,b.title AS question,b.content AS answer"
    )

    def find_by_id(self, conn, faq_id):
        return super().find_by_id(conn, faq_id)

    def insert(self, conn, member_no, question, answer):
        return super().insert(conn, member_no, question, answer)

    def update(self, conn, faq_id, question=None, answer=None):
        return super().update(conn, faq_id, question, answer)

    def delete_by_id(self, conn, faq_id):
        return super().delete_by_id(conn, faq_id)
