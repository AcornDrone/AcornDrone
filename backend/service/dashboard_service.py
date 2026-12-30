from core.database import DBConnection
from dao.dashboard_dao import DashboardDAO
from fastapi import HTTPException
from schema.dashboard_schemas import DashboardResponse, GraphResponse, UsageResponse


def get_dashboard(drone_id: str) -> DashboardResponse:
    """대시보드 드론 메인 화면 조회"""
    with DBConnection.get_connection() as conn:
        dashboard = DashboardDAO.get_dashboard(conn, drone_id)

    # 미등록·삭제 기체는 404 응답
    if dashboard is None:
        raise HTTPException(status_code=404, detail="기체를 찾을 수 없습니다.")

    return DashboardResponse.model_validate(dashboard)


def get_graph(drone_id: str) -> GraphResponse:
    """드론의 시간별 탐지 그래프 조회"""
    with DBConnection.get_connection() as conn:
        graph = DashboardDAO.get_graph(conn, drone_id)

    # 탐지 그래프 조회 결과가 없으면 404 응답
    if graph is None:
        raise HTTPException(status_code=404, detail="탐지 그래프를 찾을 수 없습니다.")

    return GraphResponse.model_validate(graph)


def get_active_count() -> UsageResponse:
    """전체 드론의 사용·미사용 현황 조회"""
    with DBConnection.get_connection() as conn:
        usage = DashboardDAO.get_usage_counts(conn)

    # 집계 결과가 없으면 0건 응답
    if usage is None:
        return UsageResponse(active=0, idle=0, total=0)

    return UsageResponse.model_validate(usage)