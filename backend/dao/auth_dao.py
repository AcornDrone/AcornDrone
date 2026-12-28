"""API-01~03. 로그아웃 토큰은 기존 auth_service가 관리한다."""

from . import execute, has_column, one, set_rowfactory


class AuthDAO:
    set_rowfactory = staticmethod(set_rowfactory)

    def do_select_one(self, member_no, conn):
        """로그인 검증 전 행을 잠근다. 비밀번호 해시는 응답에 포함하지 않는다."""
        if not has_column(conn, "member", "member_no"):
            row = one(
                conn,
                """SELECT user_id, password, name, grade
                FROM member WHERE user_id=:member_no FOR UPDATE""",
                member_no=member_no,
            )
            if row is None:
                return None
            grade = row["grade"]
            if grade in (10, "10"):
                role = "USER"
            elif grade in (20, "20"):
                role = "ADMIN"
            elif grade in (30, "30"):
                role = "SUPER"
            else:
                role = "USER"
            return {
                "member_no": row["user_id"],
                "password": row["password"],
                "name": row["name"],
                "grade": role,
                "approve_account": "Y",
                "login_fail_cnt": 0,
                "account_lock": "N",
                "death_dt": None,
            }
        return one(
            conn,
            """SELECT member_no, password, name, grade, approve_account,
                    login_fail_cnt, account_lock, death_dt
            FROM member WHERE member_no=:member_no FOR UPDATE""",
            member_no=member_no,
        )

    def do_save(self, member, conn):
        """서비스가 해시한 password를 전달한다. 일반 가입 등급은 DB 기본값을 따른다."""
        if not has_column(conn, "member", "member_no"):
            rowcount = execute(
                conn,
                """INSERT INTO member
                (user_id,password,name,login,recommend,grade,reg_dt)
                VALUES (:member_no,:password,:name,0,0,10,SYSDATE)""",
                member_no=member["member_no"],
                password=member["password"],
                name=member["name"],
            )
            return rowcount
        keys = (
            "member_no",
            "password",
            "name",
            "gender",
            "unit_name",
            "rank",
            "birth_dt",
        )
        return execute(
            conn,
            """INSERT INTO member
            (member_no,password,name,gender,unit_name,rank,birth_dt)
            VALUES (:member_no,:password,:name,:gender,:unit_name,:rank,:birth_dt)""",
            **{k: member[k] for k in keys},
        )

    def do_update(self, member_no, login_fail_cnt, account_lock, conn):
        # 잠금 기준은 auth_service의 LOGIN_MAX_FAIL 설정을 따른다.
        if account_lock not in ("N", "Y") or not 0 <= login_fail_cnt <= 9:
            raise ValueError("로그인 실패 횟수 또는 잠금 값 오류")
        if not has_column(conn, "member", "member_no"):
            return execute(
                conn,
                "UPDATE member SET login=:login_value WHERE user_id=:member_no",
                login_value=login_fail_cnt,
                member_no=member_no,
            )
        return execute(
            conn,
            """UPDATE member SET login_fail_cnt=:cnt,account_lock=:locked
            WHERE member_no=:member_no AND account_lock='N' AND death_dt IS NULL""",
            cnt=login_fail_cnt,
            locked=account_lock,
            member_no=member_no,
        )
