"""대시보드 조회 전용 DAO (API-04~06).

서비스가 연결을 열고 닫는다. 기본 함수는 dict를 반환하며, *_model 함수는
팀의 Pydantic 응답 클래스로 검증한다. 기체가 없거나 삭제된 경우 None을
반환하므로 HTTP 상태 처리는 서비스에서 맡는다.
"""

from . import one, query



class DashboardDAO:
    @staticmethod
    def select_usage(conn):
        """사용 중인 드론 수와 미사용 드론 수 조회"""
        sql = """
            SELECT COUNT(CASE WHEN status IN (1, 2) THEN 1 END) AS active,
                   COUNT(CASE WHEN status = 0 THEN 1 END) AS idle,
                   COUNT(*) AS total
            FROM drone
            WHERE del_yn = 'N'
        """
        #{'active': 3, 'idle': 1, 'total': 4}
        return one(conn, sql)
    
    @staticmethod
    def select_graph(conn, area_id):
        """최근 이미지 10장의 이미지별, 객체별 탐지 건수 조회"""
        sql = """
            SELECT i.orig_id, i.cap_dt, t.obj_cls, COUNT(t.det_id) AS cnt
            FROM (
                SELECT orig_id, cap_dt
                FROM image
                WHERE area_id = :area_id
                ORDER BY cap_dt DESC, orig_id DESC
                FETCH FIRST 10 ROWS ONLY
            ) i
            LEFT JOIN detection t
            ON t.orig_id = i.orig_id
            GROUP BY i.orig_id, i.cap_dt, t.obj_cls
            ORDER BY i.cap_dt, i.orig_id, t.obj_cls
        """
        return query(conn, sql, {"area_id": area_id})
    
    @staticmethod
    def select_objects(conn):
        """그래프에 표시할 객체 번호와 이름 조회"""
        sql = """
            SELECT obj_cls, obj_name
            FROM object_code
            ORDER BY obj_cls
        """
        return query(conn, sql)
    
    @staticmethod
    def select_hour(conn):
        """DB 시계의 현재 시각을 정시로 조회"""
        return one(conn, "SELECT TRUNC(SYSDATE, 'HH24') AS hour FROM dual")
        
    @staticmethod
    def select_main_drone(conn, drone_id):
        """메인 화면에 표시할 드론과 작전지 조회"""
        sql = """
            SELECT d.drone_id, d.drone_name, d.status,
                   a.area_id, c.area_name
            FROM drone d
            LEFT JOIN area a
            ON a.drone_id = d.drone_id AND a.del_yn = 'N'
            LEFT JOIN area_code c
            ON c.area_id = a.area_id
            WHERE d.drone_id = HEXTORAW(:drone_id) AND d.del_yn = 'N'
            ORDER BY a.area_id
        """
        return one(conn, sql, drone_id=drone_id)



