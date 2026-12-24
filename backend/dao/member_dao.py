"""AcornDrone 회원 DAO. 서비스에서 DBConnection.get_connection()으로 얻은
연결을 첫 인자로 전달하고 commit, rollback, close도 서비스에서 처리한다.
회원 조회는 AuthDAO와 같이 소문자 키의 dict를 반환한다.
회원 가입 및 비밀번호 변경 시 호출자가 해시한 password만 전달한다.
"""

from collections.abc import Mapping
from datetime import date

import oracledb

if __package__:
    from . import execute, has_column, one, page_query, query, require
    from .user_grade import Role
else:
    # backend와 backend/dao를 경로에 등록한 기존 DTO 테스트용
    from dao import execute, has_column, one, page_query, query, require
    from dao.user_grade import Role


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
        "member_no",
        "grade",
        "approve_account",
        "account_lock",
        "login_fail_cnt",
        "name",
        "unit_name",
        "rank",
        "gender",
        "birth_dt",
        "reg_dt",
        "death_dt",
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

    def do_save(self, conn: oracledb.Connection, member: object) -> int:
        """일반 회원 가입. 권한과 승인 상태는 가입 요청에서 받지 않는다."""
        sql = """
            INSERT INTO member (
                member_no, password, grade, approve_account, account_lock,
                login_fail_cnt, name, unit_name, rank, gender, birth_dt, reg_dt
            ) VALUES (
                :member_no, :password, 'user', 'N', 'N',
                0, :name, :unit_name, :rank, :gender, :birth_dt, SYSDATE
            )
        """
        fields = (
            "member_no",
            "password",
            "name",
            "unit_name",
            "rank",
            "gender",
            "birth_dt",
        )
        return self._execute(conn, sql, **_fields(member, fields))

    def do_select_one(
        self, conn: oracledb.Connection, member_no: object
    ) -> dict | None:
        """군번으로 회원 한 명을 조회한다. 비밀번호는 제외한다."""
        sql = f"SELECT {', '.join(self._PROFILE)} FROM member WHERE member_no = :member_no"
        with conn.cursor() as cursor:
            cursor.execute(sql, member_no=_number(member_no))
            self.set_rowfactory(cursor)
            return cursor.fetchone()

    def get_all(self, conn: oracledb.Connection) -> list[dict]:
        with conn.cursor() as cursor:
            cursor.execute(
                f"SELECT {', '.join(self._PROFILE)} FROM member "
                "ORDER BY reg_dt DESC, member_no"
            )
            self.set_rowfactory(cursor)
            return cursor.fetchall()

    def do_retrieve(
        self,
        conn: oracledb.Connection,
        search=None,
        page_size: int = 10,
        *,
        page_no: int = 1,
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
            SELECT {", ".join(self._PROFILE)},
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

    def get_count(self, conn: oracledb.Connection) -> int:
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM member")
            return cursor.fetchone()[0]

    def check_member_no(self, conn: oracledb.Connection, member_no: str) -> bool:
        """이미 등록된 군번이면 True를 반환한다."""
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT 1 FROM member WHERE member_no = :member_no", member_no=member_no
            )
            return cursor.fetchone() is not None

    def do_update(self, conn: oracledb.Connection, member: object) -> int:
        """기본 인적 사항을 일괄 수정한다."""
        sql = """
            UPDATE member
               SET name = :name, unit_name = :unit_name, rank = :rank,
                   gender = :gender, birth_dt = :birth_dt
             WHERE member_no = :member_no
        """
        fields = ("member_no", "name", "unit_name", "rank", "gender", "birth_dt")
        return self._execute(conn, sql, **_fields(member, fields))

    def do_delete(self, conn: oracledb.Connection, member_no: object) -> int:
        """물리 삭제. ERD의 board 테이블이 필요하며 게시글 작성자는 제외한다."""
        self._guard(conn, _number(member_no))
        sql = """
            DELETE FROM member WHERE member_no = :member_no
               AND NOT EXISTS (SELECT 1 FROM board WHERE member_no = :member_no)
        """
        return self._execute(conn, sql, member_no=_number(member_no))

    def get_login_info(self, conn: oracledb.Connection, member_no: str) -> dict | None:
        """인증 내부에서만 사용한다. 반환값을 로그나 API 응답에 포함하지 않는다."""
        fields = (
            "member_no",
            "password",
            "grade",
            "approve_account",
            "account_lock",
            "login_fail_cnt",
            "death_dt",
        )
        sql = f"SELECT {', '.join(fields)} FROM member WHERE member_no = :member_no"
        with conn.cursor() as cursor:
            cursor.execute(sql, member_no=_number(member_no))
            self.set_rowfactory(cursor)
            return cursor.fetchone()

    def increase_login_fail_cnt(self, conn: oracledb.Connection, member_no: str) -> int:
        """실패 횟수 증가와 5회 이상 잠금을 한 문장에서 처리한다."""
        sql = """
            UPDATE member
               SET login_fail_cnt = CASE WHEN login_fail_cnt < 5 THEN login_fail_cnt + 1 ELSE login_fail_cnt END,
                   account_lock = CASE WHEN login_fail_cnt >= 4 THEN 'Y' ELSE 'N' END
             WHERE member_no = :member_no AND account_lock = 'N'
        """
        return self._execute(conn, sql, member_no=member_no)

    def reset_login_fail_cnt(self, conn: oracledb.Connection, member_no: str) -> int:
        """로그인 성공 시 사용하며 잠긴 계정은 변경하지 않는다."""
        sql = """UPDATE member SET login_fail_cnt = 0
                  WHERE member_no = :member_no AND account_lock = 'N'"""
        return self._execute(conn, sql, member_no=member_no)

    def lock_account(self, conn: oracledb.Connection, member_no: str) -> int:
        return self.lock(conn, member_no)

    def unlock_account(self, conn: oracledb.Connection, member_no: str) -> int:
        return self.unlock(conn, member_no)

    def approve_account(self, conn: oracledb.Connection, member_no: str) -> int:
        return self.approve(conn, member_no)

    def update_password(
        self, conn: oracledb.Connection, member_no: str, password: str
    ) -> int:
        sql = "UPDATE member SET password = :password WHERE member_no = :member_no"
        return self._execute(conn, sql, member_no=member_no, password=password)

    def update_grade(
        self, conn: oracledb.Connection, member_no: str, grade: str
    ) -> int:
        return self.update_role(conn, member_no, grade)

    def update_death_dt(
        self, conn: oracledb.Connection, member_no: str, death_dt: date | None
    ) -> int:
        if death_dt is not None:
            self._guard(conn, member_no)
        sql = "UPDATE member SET death_dt = :death_dt WHERE member_no = :member_no"
        return self._execute(conn, sql, member_no=member_no, death_dt=death_dt)

    def get_pending_members(self, conn: oracledb.Connection) -> list[dict]:
        """승인 대기 회원을 가입 순서로 조회한다."""
        sql = f"""
            SELECT {", ".join(self._PROFILE)} FROM member
             WHERE ({self._status(conn)}) = 'pending' ORDER BY reg_dt, member_no
        """
        with conn.cursor() as cursor:
            cursor.execute(sql)
            self.set_rowfactory(cursor)
            return cursor.fetchall()

    # 관리자 및 마이페이지 회원 관리
    def _status(self, conn):
        extra = ""
        if has_column(conn, "member", "inactive_yn"):
            extra += " WHEN inactive_yn='Y' THEN 'inactive'"
        if has_column(conn, "member", "rejected_yn"):
            extra += " WHEN rejected_yn='Y' THEN 'rejected'"
        return f"""CASE WHEN death_dt IS NOT NULL THEN 'inactive' {extra}
                    WHEN account_lock='Y' THEN 'locked'
                    WHEN approve_account='N' THEN 'pending' ELSE 'active' END"""

    def find_page(self, conn, page=1, page_size=20, status=None):
        sql = f"""SELECT member_no AS user_id,LOWER(grade) AS role,
            {self._status(conn)} AS status FROM member"""
        params = {}
        if status is not None:
            if status not in ("pending", "active", "locked", "inactive", "rejected"):
                raise ValueError("회원 상태 오류")
            sql = f"SELECT * FROM ({sql}) WHERE status=:state"
            params["state"] = status
        return page_query(conn, sql, "user_id", params, page, page_size)

    def find_detail(self, conn, user_id):
        row = one(
            conn,
            f"""SELECT member_no AS user_id,LOWER(grade) AS role,
            {self._status(conn)} AS status,name,rank,unit_name AS unit,gender,
            TRUNC(MONTHS_BETWEEN(TRUNC(SYSDATE),birth_dt)/12) AS age
            FROM member WHERE member_no=:uid_value""",
            uid_value=user_id,
        )
        if row is not None:
            if has_column(conn, "member_drone", "drone_id"):
                rows = query(
                    conn,
                    """SELECT md.drone_id FROM member_drone md
                    JOIN drone d ON md.drone_id=d.drone_id
                    WHERE md.member_no=:id_value AND d.del_yn='N' ORDER BY md.drone_id""",
                    {"id_value": user_id},
                )
                row["drone_ids"] = [r["drone_id"] for r in rows]
            else:
                row["drone_ids"] = []
        return row

    def save_guide(self, conn, user_id, guide_seen=True):
        require(conn, "member", "guide_seen")
        if not isinstance(guide_seen, bool):
            raise TypeError("guide_seen은 bool이어야 합니다.")
        return execute(
            conn,
            "UPDATE member SET guide_seen=:seen WHERE member_no=:id_value",
            seen="Y" if guide_seen else "N",
            id_value=user_id,
        )

    def get_guide(self, conn, user_id):
        require(conn, "member", "guide_seen")
        row = one(
            conn,
            "SELECT guide_seen FROM member WHERE member_no=:id_value",
            id_value=user_id,
        )
        return None if row is None else row["guide_seen"] == "Y"

    def approve(self, conn, user_id, approved=True):
        if not isinstance(approved, bool):
            raise TypeError("approved는 bool이어야 합니다.")
        if not approved:
            require(conn, "member", "rejected_yn")
        change = (
            "approve_account='Y'" if approved else "rejected_yn='Y',account_lock='Y'"
        )
        return execute(
            conn,
            f"""UPDATE member SET {change}
            WHERE member_no=:id_value AND ({self._status(conn)})='pending'""",
            id_value=user_id,
        )

    def _guard(self, conn, user_id):
        # 마지막 활성 최고관리자 변경을 직렬화한다. 서비스에서 다른 회원을 잠그기 전에 호출한다.
        rows = query(
            conn,
            """SELECT member_no FROM member WHERE LOWER(grade)='super'
            AND approve_account='Y' AND account_lock='N' AND death_dt IS NULL
            ORDER BY member_no FOR UPDATE""",
        )
        if len(rows) == 1 and rows[0]["member_no"] == user_id:
            raise ValueError("마지막 활성 최고관리자는 변경할 수 없습니다.")

    def deactivate(self, conn, user_id):
        require(conn, "member", "inactive_yn")
        self._guard(conn, user_id)
        return execute(
            conn,
            """UPDATE member SET inactive_yn='Y',account_lock='Y'
            WHERE member_no=:id_value AND inactive_yn='N'""",
            id_value=user_id,
        )

    def lock(self, conn, user_id, reason=None):
        self._guard(conn, user_id)
        change, params = "account_lock='Y'", {}
        if reason is not None:
            require(conn, "member", "lock_reason")
            change += ", lock_reason=:why"
            params["why"] = reason
        return execute(
            conn,
            f"""UPDATE member SET {change}
            WHERE member_no=:id_value AND ({self._status(conn)})='active'""",
            id_value=user_id,
            **params,
        )

    def unlock(self, conn, user_id):
        extra = ",lock_reason=NULL" if has_column(conn, "member", "lock_reason") else ""
        return execute(
            conn,
            f"""UPDATE member SET account_lock='N',login_fail_cnt=0{extra}
            WHERE member_no=:id_value AND ({self._status(conn)})='locked'""",
            id_value=user_id,
        )

    def update_role(self, conn, user_id, role):
        value = Role(role.lower()).value
        if value != "super":
            self._guard(conn, user_id)
        return execute(
            conn,
            """UPDATE member SET grade=:new_role
            WHERE member_no=:id_value""",
            new_role=value,
            id_value=user_id,
        )


MemberDao = MemberDAO

# 관리자/마이페이지 호출명. 회원 탈퇴는 데이터 보존을 위해 비활성화 경로만 사용한다.
_members = MemberDAO()
get_users = _members.find_page
get_user_details = _members.find_detail
approve_user = _members.approve
lock_user = _members.lock
unlock_user = _members.unlock
delete_users = _members.deactivate
update_role = _members.update_role


def delete_account(conn, member_no: str) -> int:
    """로그인 검증을 마친 서비스에서 전달한 본인 군번만 사용한다."""
    return _members.deactivate(conn, member_no)
