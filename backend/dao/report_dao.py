"""세 게시판의 공통 SQL. 공개 메서드는 게시판 종류를 고정한다."""

import oracledb
from schema.faqs_schemas import FAQResponse, FAQSummary
from schema.notices_schemas import NoticesResponse, NoticeSummary
from schema.report_schemas import (
    CreateReportRequest,
    CreateReportResponse,
    DeleteReportResponse,
    ReportResponse,
    ReportSummary,
    UpdateReportRequest,
    UpdateReportResponse,
)

from . import execute, one, page_query, query, require


class BoardDAO:
    kind: str
    columns = "b.board_id AS id,b.title,b.content"

    @property
    def _select(self):
        return f"""SELECT b.board_id,b.member_no,b.board_type,b.reg_dt,b.mod_dt,{self.columns} FROM board b
            WHERE b.board_type=:kind AND b.del_yn='N'"""

    def find_page(self, conn, page=1, page_size=20):
        return page_query(
            conn,
            self._select,
            "b.reg_dt DESC,b.board_id DESC",
            {"kind": self.kind},
            page,
            page_size,
        )

    def get_board(self, conn):
        """API-09,13,15의 board 목록. 내부 조회용 별칭을 제외한다."""
        fields = "b.board_id,b.member_no,b.title,b.content,b.reg_dt"
        if self.kind == "작전 상황 보고":
            fields += ",b.board_type,b.mod_dt"
        rows = query(
            conn,
            f"""SELECT {fields} FROM board b
        WHERE b.board_type=:kind AND b.del_yn='N' ORDER BY b.reg_dt DESC,b.board_id DESC""",
            {"kind": self.kind},
        )
        return {"board": rows}

    def find_by_id(self, conn, board_id):
        return one(
            conn, self._select + " AND b.board_id=:bid", kind=self.kind, bid=board_id
        )

    def _insert(self, conn, member_no, title, content, *, drone_id=None):
        if not title or not content:
            raise ValueError("제목과 내용은 필수입니다.")
        with conn.cursor() as cur:
            new_id = cur.var(int)
            cur.setinputsizes(body=oracledb.DB_TYPE_CLOB)
            columns = "member_no,board_type,title,content"
            binds = ":author,:kind,:title,:body"
            params = {
                "author": member_no,
                "kind": self.kind,
                "title": title,
                "body": content,
                "new_id": new_id,
            }
            if drone_id is not None:
                columns += ",drone_id"
                binds += ",:did"
                params["did"] = drone_id
            cur.execute(
                f"INSERT INTO board({columns}) VALUES({binds}) RETURNING board_id INTO :new_id",
                params,
            )
            return int(new_id.getvalue()[0])

    def _update(
        self,
        conn,
        board_id,
        title,
        content,
        *,
        author=None,
        delete=False,
        drone_id=None,
    ):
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
        if drone_id is not None:
            fields.append("drone_id=:did")
            params["did"] = drone_id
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

    @staticmethod
    def _check_drone(conn, drone_id):
        require(conn, "board", "drone_id")
        if not drone_id or not one(
            conn,
            "SELECT drone_id FROM drone WHERE drone_id=:did AND del_yn='N' FOR UPDATE",
            did=drone_id,
        ):
            raise LookupError("등록된 기체를 찾을 수 없습니다.")

    def insert(
        self, conn, member_no, title, content, attachment=None, *, drone_id=None
    ):
        if not member_no:
            raise ValueError("로그인 군번이 필요합니다.")
        if drone_id is not None:
            self._check_drone(conn, drone_id)
        bid = self._insert(conn, member_no, title, content, drone_id=drone_id)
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
        *,
        drone_id=None,
    ):
        if not member_no:
            raise ValueError("로그인 군번이 필요합니다.")
        if remove_attachment and attachment is not None:
            raise ValueError("첨부 교체와 삭제를 동시에 요청할 수 없습니다.")
        if title is content is attachment is drone_id is None and not remove_attachment:
            raise ValueError("수정할 값이 없습니다.")
        if drone_id is not None:
            self._check_drone(conn, drone_id)
        if not self._update(
            conn, report_id, title, content, author=member_no, drone_id=drone_id
        ):
            return None
        if remove_attachment or attachment is not None:
            execute(conn, "DELETE FROM attachment WHERE board_id=:bid", bid=report_id)
        if attachment is not None:
            self._attach(conn, report_id, attachment)
        return self.find_by_id(conn, report_id)

    def delete_by_id(self, conn, report_id, member_no):
        if not member_no:
            raise ValueError("로그인 군번이 필요합니다.")
        # 요청자의 군번은 인증 서비스에서 전달한다. 타인 글 삭제 권한은 DB에서 확인한다.
        return execute(
            conn,
            """UPDATE board SET del_yn='Y',mod_dt=SYSDATE
          WHERE board_id=:bid AND board_type=:kind AND del_yn='N'
            AND (member_no=:actor OR EXISTS (
              SELECT 1 FROM member m WHERE m.member_no=:actor
                AND LOWER(m.grade) IN ('admin','super') AND m.approve_account='Y'
                AND m.account_lock='N' AND m.death_dt IS NULL))""",
            actor=member_no,
            bid=report_id,
            kind=self.kind,
        )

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


def get_reports_model(conn) -> ReportResponse:
    rows = ReportDAO().get_board(conn)["board"]
    return ReportResponse(board=[ReportSummary.model_validate(row) for row in rows])


def get_notices_model(conn) -> NoticesResponse:
    rows = NoticeDAO().get_board(conn)["board"]
    return NoticesResponse(board=[NoticeSummary.model_validate(row) for row in rows])


def get_faqs_model(conn) -> FAQResponse:
    rows = FaqDAO().get_board(conn)["board"]
    return FAQResponse(board=[FAQSummary.model_validate(row) for row in rows])


def _detail(conn, kind, board_id):
    return one(
        conn,
        """SELECT board_id,member_no,title,content,reg_dt FROM board
        WHERE board_id=:bid AND board_type=:kind AND del_yn='N'""",
        bid=board_id,
        kind=kind,
    )


def get_notice_model(conn, notice_id: int) -> NoticeSummary | None:
    row = _detail(conn, NoticeDAO.kind, notice_id)
    return None if row is None else NoticeSummary.model_validate(row)


def get_faq_model(conn, faq_id: int) -> FAQSummary | None:
    row = _detail(conn, FaqDAO.kind, faq_id)
    return None if row is None else FAQSummary.model_validate(row)


def create_reports(conn, data: CreateReportRequest, member_no: str) -> ReportSummary:
    data = CreateReportRequest.model_validate(data)
    row = ReportDAO().insert(
        conn, member_no, data.title, data.content, drone_id=data.drone_id
    )
    return ReportSummary.model_validate(row)


def update_reports(
    conn, report_id: int, data: UpdateReportRequest, member_no: str
) -> ReportSummary | None:
    data = UpdateReportRequest.model_validate(data)
    row = ReportDAO().update(
        conn, report_id, member_no, **data.model_dump(exclude_unset=True)
    )
    return None if row is None else ReportSummary.model_validate(row)


def delete_reports(conn, report_id: int, member_no: str) -> int:
    return ReportDAO().delete_by_id(conn, report_id, member_no)


# 기존 호출부는 dict 반환을 유지한다. 모델이 필요한 서비스는 *_model 함수를 호출한다.
def get_reports(conn):
    return get_reports_model(conn).model_dump()


def get_notices(conn):
    return get_notices_model(conn).model_dump()


def get_faqs(conn):
    return get_faqs_model(conn).model_dump()


def get_notice(conn, notice_id):
    item = get_notice_model(conn, notice_id)
    return None if item is None else item.model_dump()


def get_faq(conn, faq_id):
    item = get_faq_model(conn, faq_id)
    return None if item is None else item.model_dump()


# Router의 상세조회 이름. 없는 글은 서비스가 404로 변환할 수 있도록 None을 반환한다.
select_notice = get_notice_model
select_faq = get_faq_model


def create_reports_model(
    conn, data: CreateReportRequest, member_no: str
) -> CreateReportResponse:
    create_reports(conn, data, member_no)
    return CreateReportResponse(success=True, message="보고서를 등록했습니다.")


def update_reports_model(
    conn, report_id: int, data: UpdateReportRequest, member_no: str
) -> UpdateReportResponse | None:
    if update_reports(conn, report_id, data, member_no) is None:
        return None
    return UpdateReportResponse(success=True, message="보고서를 수정했습니다.")


def delete_reports_model(
    conn, report_id: int, member_no: str
) -> DeleteReportResponse | None:
    if delete_reports(conn, report_id, member_no) != 1:
        return None
    return DeleteReportResponse(
        success=True, message="보고서를 삭제했습니다.", del_yn=True
    )


# 관리자 권한 확인 후 서비스에서만 호출한다.
create_notice = NoticeDAO().insert
update_notice = NoticeDAO().update
delete_notice = NoticeDAO().delete_by_id
create_faqs = FaqDAO().insert


def update_faqs(conn, faqs_id, question=None, answer=None):
    return FaqDAO().update(conn, faqs_id, question, answer)


def delete_faqs(conn, faqs_id):
    return FaqDAO().delete_by_id(conn, faqs_id)
