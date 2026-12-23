"""API-04,05,22~27,40. user_id는 member_no. 권한 확인은 서비스가 먼저 수행한다."""

from ._db import execute, has_column, one, page_query, query, require
from .user_grade import Role


class UserRepository:  # (가칭)
    def _status(self, conn):
        extra = ""
        if has_column(conn, "member", "inactive_yn"):
            extra = """WHEN inactive_yn='Y' THEN 'inactive'
                       WHEN rejected_yn='Y' THEN 'rejected'"""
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

    def get_guide(self, conn, user_id):  # (가칭)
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


_repo = UserRepository()
deactivate = _repo.deactivate
save_guide = _repo.save_guide
get_guide = _repo.get_guide
find_page = _repo.find_page
approve = _repo.approve
find_detail = _repo.find_detail
lock = _repo.lock
unlock = _repo.unlock
update_role = _repo.update_role
