"""AcornDrone 회원 DAO. 서비스에서 DBConnection.get_connection()으로 얻은
연결을 첫 인자로 전달하고 commit, rollback, close도 서비스에서 처리한다.
회원 조회는 AuthDAO와 같이 소문자 키의 dict를 반환한다.
회원 가입 및 비밀번호 변경 시 호출자가 해시한 password만 전달한다.
"""

from collections.abc import Mapping
from datetime import date

import oracledb


def _values(obj):
    """dict 또는 필드가 속성으로 정의된 DTO를 읽는다."""
    return obj if isinstance(obj, Mapping) else vars(obj)


def _number(member):
    if isinstance(member, str):
        value = member
    else:
        fields = _values(member)
        value = fields.get("member_no", fields.get("user_id"))
    if not isinstance(value, str) or not value.strip():
        raise ValueError("member_no가 필요합니다.")
    return value


def _fields(member, keys):
    values = _values(member)
    missing = [key for key in keys if key != "member_no" and values.get(key) is None]
    if missing:
        raise ValueError("필수 회원 정보 누락: " + ", ".join(missing))
    return {key: _number(member) if key == "member_no" else values[key] for key in keys}


class MemberDAO:
    """member 테이블 접근. 변경 메서드는 처리한 행 수를 반환한다."""

    _PROFILE = (
        "member_no", "grade", "approve_account", "account_lock",
        "login_fail_cnt", "name", "unit_name", "rank", "gender",
        "birth_dt", "reg_dt", "death_dt",
    )

    @staticmethod
    def set_rowfactory(cursor):
        columns = [item[0].lower() for item in cursor.description]
        cursor.rowfactory = lambda *row: dict(zip(columns, row, strict=True))

    @staticmethod
    def _execute(conn: oracledb.Connection, sql: str, **params: object) -> int:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.rowcount

    def do_save(self, conn: oracledb.Connection, member: object) -> int:  # (가칭)
        """일반 회원 가입. 권한과 승인 상태는 가입 요청에서 받지 않는다."""
        sql = """
            INSERT INTO member (
                member_no, password, grade, approve_account, account_lock,
                login_fail_cnt, name, unit_name, rank, gender, birth_dt, reg_dt
            ) VALUES (
                :member_no, :password, 'USER', 'N', 'N',
                0, :name, :unit_name, :rank, :gender, :birth_dt, SYSDATE
            )
        """
        fields = ("member_no", "password", "name", "unit_name", "rank", "gender", "birth_dt")
        return self._execute(conn, sql, **_fields(member, fields))

    def do_select_one(self, conn: oracledb.Connection, member_no: object) -> dict | None:  # (가칭)
        """군번으로 회원 한 명을 조회한다. 비밀번호는 제외한다."""
        sql = f"SELECT {', '.join(self._PROFILE)} FROM member WHERE member_no = :member_no"
        with conn.cursor() as cursor:
            cursor.execute(sql, member_no=_number(member_no))
            self.set_rowfactory(cursor)
            return cursor.fetchone()

    def get_all(self, conn: oracledb.Connection) -> list[dict]:
        with conn.cursor() as cursor:
            cursor.execute(f"SELECT {', '.join(self._PROFILE)} FROM member "
                           "ORDER BY reg_dt DESC, member_no")
            self.set_rowfactory(cursor)
            return cursor.fetchall()

    def do_retrieve(
        self, conn: oracledb.Connection, search=None, page_size: int = 10,
        *, page_no: int = 1
    ) -> list[dict]:
        """do_retrieve(conn, search)와 기존 (conn, page_no, page_size) 지원.
        search_div는 10 군번, 20 이름이며 검색어로 시작하는 행을 찾는다.
        """
        if isinstance(search, int):
            page_no = search
            search = None
        options = {} if search is None else _values(search)
        page_no = options.get("page_no", page_no)
        page_size = options.get("page_size", page_size)
        if page_no < 1 or page_size < 1:
            raise ValueError("페이지 번호와 페이지 크기는 1 이상이어야 합니다.")
        div = options.get("search_div") or ""
        word = options.get("search_word") or ""
        columns = {"10": "member_no", "20": "name"}
        if div and div not in columns:
            raise ValueError("검색 구분은 10(군번) 또는 20(이름)입니다.")
        params = {"start_row": (page_no - 1) * page_size, "page_size": page_size}
        where = ""
        if word:
            if not div:
                raise ValueError("검색어를 입력하면 검색 구분도 지정해야 합니다.")
            where = f"WHERE INSTR({columns[div]}, :search_word) = 1"
            params["search_word"] = word
        sql = f"""
            SELECT {', '.join(self._PROFILE)},
                   ROW_NUMBER() OVER (ORDER BY reg_dt DESC, member_no) AS no,
                   COUNT(*) OVER () AS total_cnt
              FROM member
              {where}
             ORDER BY reg_dt DESC, member_no
             OFFSET :start_row ROWS FETCH NEXT :page_size ROWS ONLY
        """
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            self.set_rowfactory(cursor)
            return cursor.fetchall()

    def get_count(self, conn: oracledb.Connection) -> int:  # (가칭)
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM member")
            return cursor.fetchone()[0]

    def check_member_no(self, conn: oracledb.Connection, member_no: str) -> bool:  # (가칭)
        """이미 등록된 군번이면 True를 반환한다."""
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1 FROM member WHERE member_no = :member_no", member_no=member_no)
            return cursor.fetchone() is not None

    def do_update(self, conn: oracledb.Connection, member: object) -> int:  # (가칭)
        """기본 인적 사항을 일괄 수정한다."""
        sql = """
            UPDATE member
               SET name = :name, unit_name = :unit_name, rank = :rank,
                   gender = :gender, birth_dt = :birth_dt
             WHERE member_no = :member_no
        """
        fields = ("member_no", "name", "unit_name", "rank", "gender", "birth_dt")
        return self._execute(conn, sql, **_fields(member, fields))

    def do_delete(self, conn: oracledb.Connection, member_no: object) -> int:  # (가칭)
        """물리 삭제. ERD의 board 테이블이 필요하며 게시글 작성자는 제외한다."""
        sql = """
            DELETE FROM member WHERE member_no = :member_no
               AND NOT EXISTS (SELECT 1 FROM board WHERE member_no = :member_no)
        """
        return self._execute(conn, sql, member_no=_number(member_no))

    def get_login_info(self, conn: oracledb.Connection, member_no: str) -> dict | None:  # (가칭)
        """인증 내부에서만 사용한다. 반환값을 로그나 API 응답에 포함하지 않는다."""
        fields = ("member_no", "password", "grade", "approve_account",
                  "account_lock", "login_fail_cnt", "death_dt")
        sql = f"SELECT {', '.join(fields)} FROM member WHERE member_no = :member_no"
        with conn.cursor() as cursor:
            cursor.execute(sql, member_no=_number(member_no))
            self.set_rowfactory(cursor)
            return cursor.fetchone()

    def increase_login_fail_cnt(self, conn: oracledb.Connection, member_no: str) -> int:  # (가칭)
        """실패 횟수 증가와 5회 이상 잠금을 한 문장에서 처리한다."""
        sql = """
            UPDATE member
               SET login_fail_cnt = CASE WHEN login_fail_cnt < 5 THEN login_fail_cnt + 1 ELSE login_fail_cnt END,
                   account_lock = CASE WHEN login_fail_cnt >= 4 THEN 'Y' ELSE 'N' END
             WHERE member_no = :member_no AND account_lock = 'N'
        """
        return self._execute(conn, sql, member_no=member_no)

    def reset_login_fail_cnt(self, conn: oracledb.Connection, member_no: str) -> int:  # (가칭)
        """로그인 성공 시 사용하며 잠긴 계정은 변경하지 않는다."""
        sql = """UPDATE member SET login_fail_cnt = 0
                  WHERE member_no = :member_no AND account_lock = 'N'"""
        return self._execute(conn, sql, member_no=member_no)

    def lock_account(self, conn: oracledb.Connection, member_no: str) -> int:  # (가칭)
        sql = "UPDATE member SET account_lock = 'Y' WHERE member_no = :member_no"
        return self._execute(conn, sql, member_no=member_no)

    def unlock_account(self, conn: oracledb.Connection, member_no: str) -> int:  # (가칭)
        sql = """UPDATE member SET account_lock = 'N', login_fail_cnt = 0
                  WHERE member_no = :member_no"""
        return self._execute(conn, sql, member_no=member_no)

    def approve_account(self, conn: oracledb.Connection, member_no: str) -> int:  # (가칭) 메서드명
        sql = """UPDATE member SET approve_account = 'Y'
                  WHERE member_no = :member_no AND approve_account = 'N'"""
        return self._execute(conn, sql, member_no=member_no)

    def update_password(  # (가칭)
        self, conn: oracledb.Connection, member_no: str, password: str
    ) -> int:
        sql = "UPDATE member SET password = :password WHERE member_no = :member_no"
        return self._execute(conn, sql, member_no=member_no, password=password)

    def update_grade(self, conn: oracledb.Connection, member_no: str, grade: str) -> int:  # (가칭)
        grade = grade.upper()
        if grade not in ("SUPER", "ADMIN", "USER"):
            raise ValueError("허용되지 않은 회원 등급입니다.")
        sql = "UPDATE member SET grade = :grade WHERE member_no = :member_no"
        return self._execute(conn, sql, member_no=member_no, grade=grade)

    def update_death_dt(  # (가칭)
        self, conn: oracledb.Connection, member_no: str, death_dt: date | None
    ) -> int:
        sql = "UPDATE member SET death_dt = :death_dt WHERE member_no = :member_no"
        return self._execute(conn, sql, member_no=member_no, death_dt=death_dt)

    def get_pending_members(self, conn: oracledb.Connection) -> list[dict]:  # (가칭)
        """승인 대기 회원을 가입 순서로 조회한다."""
        sql = f"""
            SELECT {', '.join(self._PROFILE)} FROM member
             WHERE approve_account = 'N' ORDER BY reg_dt, member_no
        """
        with conn.cursor() as cursor:
            cursor.execute(sql)
            self.set_rowfactory(cursor)
            return cursor.fetchall()


# (가칭) 초안의 클래스명으로 import하는 코드도 지원한다.
MemberDao = MemberDAO
