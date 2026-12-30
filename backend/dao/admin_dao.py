"""관리자 기능 DAO. 회원, 드론, 작전지, 게시글(공지, FAQ, 보고)"""
from . import execute, one, page_query, query


class AdminDAO:
    # 화면에 보여 줄 회원 상태. 잠금을 가장 먼저 본다
    STATUS = """CASE WHEN account_lock = 'Y' OR death_dt IS NOT NULL THEN 'locked'
                     WHEN approve_account = 'N' THEN 'pending'
                     ELSE 'approved' END"""

    #=============================
    # 1. 회원
    #=============================
    @staticmethod
    def get_users(conn, status, keyword, page, page_size):
        """회원 목록을 최신순으로 한 페이지만 조회. status와 keyword가 None이면 전체"""
        sql = f"""
            SELECT u.member_no, u.name, u.rank, u.unit_name, u.reg_dt, u.grade, u.status
            FROM (
                SELECT member_no, name, rank, unit_name, reg_dt, grade,
                       {AdminDAO.STATUS} AS status
                FROM member
            ) u
            WHERE (:status IS NULL OR u.status = :status)
              AND (:keyword IS NULL
                   OR INSTR(u.member_no, :keyword) > 0
                   OR INSTR(u.name, :keyword) > 0
                   OR INSTR(u.unit_name, :keyword) > 0)
        """
        return page_query(
            conn,
            sql,
            "u.reg_dt DESC, u.member_no",
            {"status": status, "keyword": keyword},
            page,
            page_size,
        )

    @staticmethod
    def count_users(conn):
        """상태별 회원 수 조회"""
        sql = f"""
            SELECT COUNT(CASE WHEN u.status = 'pending' THEN 1 END) AS pending,
                   COUNT(CASE WHEN u.status = 'approved' THEN 1 END) AS approved,
                   COUNT(CASE WHEN u.status = 'locked' THEN 1 END) AS locked
            FROM (SELECT {AdminDAO.STATUS} AS status FROM member) u
        """
        return one(conn, sql)

    @staticmethod
    def select_user(conn, user_id):
        """회원 한 명 조회. 비밀번호는 읽지 않는다. 없으면 None"""
        sql = f"""
            SELECT member_no, name, rank, unit_name, reg_dt, grade,
                   {AdminDAO.STATUS} AS status,
                   gender, birth_dt, login_fail_cnt, death_dt
            FROM member
            WHERE member_no = :user_id
        """
        return one(conn, sql, user_id=user_id)

    @staticmethod
    def approve_user(conn, user_id):
        """가입 승인"""
        sql = """
            UPDATE member
            SET approve_account = 'Y'
            WHERE member_no = :user_id AND approve_account = 'N'
        """
        return execute(conn, sql, user_id=user_id)

    @staticmethod
    def lock_user(conn, user_id, death_dt):
        """회원 잠금. 사망일자가 없으면 NULL로 저장"""
        sql = """
            UPDATE member
            SET account_lock = 'Y', death_dt = :death_dt
            WHERE member_no = :user_id
        """
        return execute(conn, sql, user_id=user_id, death_dt=death_dt)

    @staticmethod
    def unlock_user(conn, user_id):
        """잠금 해제. 사망일자가 남으면 로그인이 막히므로 함께 지운다"""
        sql = """
            UPDATE member
            SET account_lock = 'N', login_fail_cnt = 0, death_dt = NULL
            WHERE member_no = :user_id
        """
        return execute(conn, sql, user_id=user_id)

    #=============================
    # 2. 드론
    #=============================
    @staticmethod
    def create_drone(conn, drone_id, drone_name, status):
        """드론 등록"""
        sql = """
            INSERT INTO drone (drone_id, drone_name, status)
            VALUES (HEXTORAW(:drone_id), :drone_name, :status)
        """
        return execute(conn, sql, drone_id=drone_id, drone_name=drone_name, status=status)

    @staticmethod
    def update_drone(conn, drone_id, status):
        """드론 상태 변경"""
        sql = """
            UPDATE drone
            SET status = :status
            WHERE drone_id = HEXTORAW(:drone_id) AND del_yn = 'N'
        """
        return execute(conn, sql, drone_id=drone_id, status=status)

    @staticmethod
    def delete_drone(conn, drone_id):
        """드론 삭제. 행은 남기고 del_yn만 Y로 바꾼다"""
        sql = """
            UPDATE drone
            SET del_yn = 'Y'
            WHERE drone_id = HEXTORAW(:drone_id) AND del_yn = 'N'
        """
        return execute(conn, sql, drone_id=drone_id)

    #=============================
    # 3. 작전지
    #=============================
    @staticmethod
    def get_areas(conn):
        """작전지 목록과 배치된 드론 조회"""
        sql = """
            SELECT a.area_id, c.area_name, a.area_info, a.drone_id, d.drone_name
            FROM area a
            JOIN area_code c
            ON c.area_id = a.area_id
            LEFT JOIN drone d
            ON d.drone_id = a.drone_id AND d.del_yn = 'N'
            WHERE a.del_yn = 'N'
            ORDER BY a.area_id
        """
        return query(conn, sql)

    @staticmethod
    def select_area_name(conn, area_name):
        """같은 이름의 작전지 조회. 없으면 None"""
        sql = """
            SELECT a.area_id
            FROM area a
            JOIN area_code c
            ON c.area_id = a.area_id
            WHERE LOWER(c.area_name) = LOWER(:area_name) AND a.del_yn = 'N'
        """
        return one(conn, sql, area_name=area_name)

    @staticmethod
    def select_next_area_id(conn):
        """새 작전지 번호 (가장 큰 번호 + 1)"""
        return one(conn, "SELECT COALESCE(MAX(area_id), -1) + 1 AS area_id FROM area_code")

    @staticmethod
    def create_area_code(conn, area_id, area_name):
        """작전지 이름 등록. area보다 먼저 넣어야 한다"""
        sql = """
            INSERT INTO area_code (area_id, area_name)
            VALUES (:area_id, :area_name)
        """
        return execute(conn, sql, area_id=area_id, area_name=area_name)

    @staticmethod
    def create_area(conn, area_id, area_info):
        """작전지 등록"""
        sql = """
            INSERT INTO area (area_id, area_info)
            VALUES (:area_id, :area_info)
        """
        return execute(conn, sql, area_id=area_id, area_info=area_info)

    @staticmethod
    def update_area_code(conn, area_id, area_name):
        """작전지 이름 수정"""
        sql = """
            UPDATE area_code
            SET area_name = :area_name
            WHERE area_id = :area_id
        """
        return execute(conn, sql, area_id=area_id, area_name=area_name)

    @staticmethod
    def update_area(conn, area_id, area_info):
        """작전지 설명 수정"""
        sql = """
            UPDATE area
            SET area_info = :area_info
            WHERE area_id = :area_id AND del_yn = 'N'
        """
        return execute(conn, sql, area_id=area_id, area_info=area_info)

    @staticmethod
    def delete_area(conn, area_id):
        """작전지 삭제. 드론이 배치된 곳은 지우지 않는다"""
        sql = """
            UPDATE area
            SET del_yn = 'Y'
            WHERE area_id = :area_id AND drone_id IS NULL AND del_yn = 'N'
        """
        return execute(conn, sql, area_id=area_id)

    #=============================
    # 4. 게시글 (board_type: notice, faq, report)
    #=============================
    @staticmethod
    def create_board(conn, member_no, board_type, title, content):
        """공지사항, FAQ 등록"""
        sql = """
            INSERT INTO board (member_no, board_type, title, content)
            VALUES (:member_no, :board_type, :title, :content)
        """
        return execute(
            conn, sql, member_no=member_no, board_type=board_type, title=title, content=content
        )

    @staticmethod
    def update_board(conn, board_id, board_type, title, content):
        """공지사항, FAQ 수정"""
        sql = """
            UPDATE board
            SET title = :title, content = :content, mod_dt = SYSDATE
            WHERE board_id = :board_id AND board_type = :board_type AND del_yn = 'N'
        """
        return execute(
            conn, sql, board_id=board_id, board_type=board_type, title=title, content=content
        )

    @staticmethod
    def delete_board(conn, board_id, board_type):
        """공지사항, FAQ, 보고 삭제. 행은 남기고 del_yn만 Y로 바꾼다"""
        sql = """
            UPDATE board
            SET del_yn = 'Y'
            WHERE board_id = :board_id AND board_type = :board_type AND del_yn = 'N'
        """
        return execute(conn, sql, board_id=board_id, board_type=board_type)
