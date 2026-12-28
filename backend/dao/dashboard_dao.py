"""대시보드 조회 전용. 응답 조립과 시간 변환은 dashboard_service가 담당한다."""

from . import one, query
from .cctv_dao import DRONE_SELECT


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
        return one(conn, sql)

    @staticmethod
    def select_graph(conn, area_id):
        """최근 이미지 10장의 이미지별, 객체별 탐지 건수 조회"""
        if area_id is None:
            return []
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
    def select_main_drone(conn, drone_id):
        """CCTV 목록 제한과 무관하게 요청한 기체 한 대를 조회한다."""
        return one(conn, DRONE_SELECT + " AND d.drone_id = :drone_id", drone_id=drone_id)
