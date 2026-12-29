"""대시보드 조회 전용 DAO (API-04~06).

서비스가 연결을 열고 닫는다. 기본 함수는 dict를 반환하며, *_model 함수는
팀의 Pydantic 응답 클래스로 검증한다. 기체가 없거나 삭제된 경우 None을
반환하므로 HTTP 상태 처리는 서비스에서 맡는다.
"""

from . import one, query
from .cctv_dao import CCTVDAO, drone_summary

KST = timezone(timedelta(hours=9))

if TYPE_CHECKING:
    from schema.dashboard_schemas import DashboardResponse, GraphResponse, UsageResponse


# CCTV와 동일하게 활성 작전지가 여러 개이면 번호가 가장 작은 곳을 선택한다.
# 객체 코드에서 집계 결과로 외부 조인해 탐지되지 않은 분류도 유지한다.
_GRAPH_SQL = """
    WITH target AS (
        SELECT d.drone_id, MIN(a.area_id) AS area_id
          FROM drone d
          LEFT JOIN area a ON a.drone_id=d.drone_id AND a.del_yn='N'
         WHERE d.drone_id=:did AND d.del_yn='N'
         GROUP BY d.drone_id
    ), hourly AS (
        SELECT t.obj_cls, TRUNC(t.det_dt,'HH24') AS bucket, COUNT(*) AS cnt
          FROM target x
          JOIN image i ON i.area_id=x.area_id
          JOIN detection t ON t.orig_id=i.orig_id
         WHERE t.det_dt >= :start_dt AND t.det_dt <= :end_dt
         GROUP BY t.obj_cls, TRUNC(t.det_dt,'HH24')
    )
    SELECT x.drone_id, o.obj_cls, o.obj_name, h.bucket, h.cnt
      FROM target x
      LEFT JOIN object_code o ON 1=1
      LEFT JOIN hourly h ON h.obj_cls=o.obj_cls
     ORDER BY o.obj_cls, h.bucket
"""


def _check_id(drone_id: str) -> None:
    if not isinstance(drone_id, str) or not drone_id.strip():
        raise ValueError("drone_id가 필요합니다.")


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
    def get_dashboard(conn, drone_id: str) -> dict | None:
        """API-04. 최신 두 이미지, 다음 순번, 촬영 시각을 포함한 메인 화면."""
        _check_id(drone_id)
        screen = CCTVDAO().get_drone(conn, drone_id)
        if screen is None:
            return None
        row = drone_summary(screen)
        stamp = screen["capture_time"]
        if isinstance(stamp, datetime) and stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=KST)
        # CCTV/명세서의 area는 현재 DashboardResponse에서 areas로 선언돼 있다.
        return {
            "drone_id": row["drone_id"],
            "drone_name": row["drone_name"],
            "status": row["status"],
            "areas": row["area"],
            "capture_time": stamp,
        }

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
            WHERE d.drone_id = :drone_id AND d.del_yn = 'N'
            ORDER BY a.area_id
        """
        return one(conn, sql, drone_id=drone_id)



