"""대시보드 조회 전용 DAO (API-04~06).

서비스가 연결을 열고 닫는다. 기본 함수는 dict를 반환하며, *_model 함수는
팀의 Pydantic 응답 클래스로 검증한다. 기체가 없거나 삭제된 경우 None을
반환하므로 HTTP 상태 처리는 서비스에서 맡는다.
"""

from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

from . import one, query
from .cctv_dao import CCTVDAO2, drone_summary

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
    """인스턴스 호출과 모듈 함수 호출을 모두 지원한다."""

    @staticmethod
    def get_dashboard(conn, drone_id: str) -> dict | None:
        """API-04. 최신 두 이미지, 다음 순번, 촬영 시각을 포함한 메인 화면."""
        _check_id(drone_id)
        screen = CCTVDAO2().get_drone(conn, drone_id)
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
    def get_graph(conn, drone_id: str, *, now: datetime | None = None) -> dict | None:
        """API-05. 현재 정시와 앞선 다섯 정시별 탐지 건수. Oracle DATE는 한국 시각."""
        _check_id(drone_id)
        end = now if now is not None else datetime.now(KST)
        if end.tzinfo is not None:
            end = end.astimezone(KST).replace(tzinfo=None)
        start = end.replace(minute=0, second=0, microsecond=0) - timedelta(hours=5)
        hours = [start + timedelta(hours=i) for i in range(6)]
        rows = query(
            conn, _GRAPH_SQL, {"did": drone_id, "start_dt": start, "end_dt": end}
        )
        if not rows:
            return None

        labels = {}
        counts = {}
        for row in rows:
            code = row["obj_cls"]
            if code is None:
                continue
            labels[code] = row["obj_name"]
            if row["bucket"] is not None:
                counts[code, row["bucket"]] = row["cnt"]

        if not labels:
            return None
        return {
            "drone_id": rows[0]["drone_id"],
            "times": [hour.replace(tzinfo=KST) for hour in hours],
            "series": [
                {
                    "label": label,
                    "counts": [counts.get((code, hour), 0) for hour in hours],
                }
                for code, label in labels.items()
            ],
        }

    @staticmethod
    def get_active_count(conn) -> dict:
        """API-06. 사용 중과 복귀 중은 active, 미사용은 idle로 집계한다."""
        return one(
            conn,
            """SELECT COUNT(CASE WHEN status IN (1,2) THEN 1 END) AS active,
            COUNT(CASE WHEN status=0 THEN 1 END) AS idle FROM drone WHERE del_yn='N'""",
        )

    get_usage_counts = get_active_count

    @classmethod
    def get_dashboard_model(cls, conn, drone_id: str) -> "DashboardResponse | None":
        from schema.dashboard_schemas import DashboardResponse

        row = cls.get_dashboard(conn, drone_id)
        return None if row is None else DashboardResponse.model_validate(row)

    @classmethod
    def get_graph_model(
        cls, conn, drone_id: str, *, now: datetime | None = None
    ) -> "GraphResponse | None":
        from schema.dashboard_schemas import GraphResponse

        row = cls.get_graph(conn, drone_id, now=now)
        return None if row is None else GraphResponse.model_validate(row)

    @classmethod
    def get_usage_model(cls, conn) -> "UsageResponse":
        from schema.dashboard_schemas import UsageResponse

        return UsageResponse.model_validate(cls.get_active_count(conn))


get_dashboard = DashboardDAO.get_dashboard
get_graph = DashboardDAO.get_graph
get_active_count = DashboardDAO.get_active_count
get_usage_counts = DashboardDAO.get_usage_counts
get_dashboard_model = DashboardDAO.get_dashboard_model
get_graph_model = DashboardDAO.get_graph_model
get_usage_model = DashboardDAO.get_usage_model
