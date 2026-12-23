from core.database import DBConnection
from dao import drone_dao
from fastapi import HTTPException
from schema.dashboard_schemas import DashboardResponse, GraphResponse, UsageResponse


def get_dashboard(drone_id: str) -> DashboardResponse:
    with DBConnection.get_connection() as conn:
        dashboard = drone_dao.get_dashboard(conn, drone_id)

    # 미등록·삭제 기체는 404 응답
    if dashboard is None:
        raise HTTPException(status_code=404, detail="기체를 찾을 수 없습니다.")

    return dashboard


def get_graph(drone_id: str) -> GraphResponse:
    with DBConnection.get_connection() as conn:
        graph = drone_dao.get_graph(conn, drone_id)

    # 탐지 그래프 조회 결과가 없으면 404 응답
    if graph is None:
        raise HTTPException(status_code=404, detail="탐지 그래프를 찾을 수 없습니다.")

    return graph


def get_active_count() -> UsageResponse:
    with DBConnection.get_connection() as conn:
        usage = drone_dao.get_usage_counts(conn)

    # 집계 결과가 없으면 0건 응답
    if usage is None:
        return UsageResponse(active=0, idle=0)

    return usage
