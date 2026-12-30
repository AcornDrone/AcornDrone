"""대시보드 조회 전용 DAO (API-04~06).

서비스가 연결을 열고 닫는다. 기본 함수는 dict를 반환하며, *_model 함수는
팀의 Pydantic 응답 클래스로 검증한다. 기체가 없거나 삭제된 경우 None을
반환하므로 HTTP 상태 처리는 서비스에서 맡는다.
"""

from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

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


def _to_kst_hour(value) -> datetime:
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if value.tzinfo is None:
        return value.replace(tzinfo=KST)
    return value.astimezone(KST)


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
    def get_usage_counts(conn) -> dict:
        row = DashboardDAO.select_usage(conn)
        if row is None:
            return {"active": 0, "idle": 0, "total": 0}
        active = row.get("active") or 0
        idle = row.get("idle") or 0
        total = row.get("total")
        return {"active": active, "idle": idle, "total": active + idle if total is None else total}

    @staticmethod
    def get_active_count(conn) -> dict:
        return DashboardDAO.get_usage_counts(conn)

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
        return {
            "drone_id": row["drone_id"],
            "drone_name": row["drone_name"],
            "status": row["status"],
            "area": row["area"],
            "capture_time": stamp,
        }

    @staticmethod
    def get_graph(conn, drone_id: str, *, now: datetime | None = None) -> dict | None:
        """API-05. 최근 6개 정시(KST) 구간별 객체 탐지 건수."""
        _check_id(drone_id)
        if now is None:
            hour_row = DashboardDAO.select_hour(conn)
            base = _to_kst_hour(hour_row["hour"])
            end_dt = base.replace(tzinfo=None) + timedelta(minutes=59, seconds=59)
        else:
            current = _to_kst_hour(now)
            base = current.replace(minute=0, second=0, microsecond=0)
            end_dt = current.replace(tzinfo=None)

        times = [base - timedelta(hours=offset) for offset in range(5, -1, -1)]
        start_dt = times[0].replace(tzinfo=None)
        rows = query(conn, _GRAPH_SQL, {"did": drone_id, "start_dt": start_dt, "end_dt": end_dt})
        if not rows or all(r["obj_cls"] is None for r in rows):
            return None

        bucket_index = {t.replace(tzinfo=None): idx for idx, t in enumerate(times)}
        series_map: dict[int, dict] = {}
        for r in rows:
            cls_id = r["obj_cls"]
            if cls_id is None:
                continue
            entry = series_map.setdefault(
                cls_id, {"label": r["obj_name"], "counts": [0] * len(times)}
            )
            bucket = r["bucket"]
            if bucket is not None:
                key = _to_kst_hour(bucket).replace(tzinfo=None, minute=0, second=0, microsecond=0)
                idx = bucket_index.get(key)
                if idx is not None:
                    entry["counts"][idx] += r["cnt"] or 0

        return {
            "drone_id": drone_id,
            "times": times,
            "series": [series_map[k] for k in sorted(series_map)],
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


# 모듈 레벨 호환 함수 (drone_dao 및 테스트용)
get_dashboard = DashboardDAO.get_dashboard
get_graph = DashboardDAO.get_graph
get_usage_counts = DashboardDAO.get_usage_counts
get_active_count = DashboardDAO.get_active_count


def get_dashboard_model(conn, drone_id: str) -> "DashboardResponse | None":
    from schema.dashboard_schemas import DashboardResponse

    row = get_dashboard(conn, drone_id)
    return None if row is None else DashboardResponse.model_validate(row)


def get_graph_model(conn, drone_id: str, *, now: datetime | None = None) -> "GraphResponse | None":
    from schema.dashboard_schemas import GraphResponse

    row = get_graph(conn, drone_id, now=now)
    return None if row is None else GraphResponse.model_validate(row)


def get_usage_model(conn) -> "UsageResponse":
    from schema.dashboard_schemas import UsageResponse

    return UsageResponse.model_validate(get_usage_counts(conn))



