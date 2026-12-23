"""세 게시판의 공통 SQL. 공개 메서드는 게시판 종류를 고정한다."""

import oracledb

from ._db import one, page_query


class BoardDAO:  # (가칭)
    kind: str
    columns = "b.board_id AS id,b.title,b.content"

    @property
    def _select(self):
        return f"""SELECT {self.columns} FROM board b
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


class AdminBoard(BoardDAO):  # (가칭) 관리자 권한은 서비스에서 검증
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
