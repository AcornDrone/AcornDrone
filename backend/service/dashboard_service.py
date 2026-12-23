from core.database import DBConnection
from dao import drone_dao
from fastapi import HTTPException
from schema.dashboard_schemas import DashboardResponse, GraphResponse, UsageResponse
from schema.drone_schemas import Drone


def get_dashboard(drone_id: str) -> DashboardResponse:
    with DBConnection.get_connection() as conn:
        dashboard = drone_dao.get_dashboard(conn, drone_id)

    # 미등록·삭제 기체는 404 응답
    if dashboard is None:
        raise HTTPException(status_code=404, detail="기체를 찾을 수 없습니다.")

    return dashboard


def get_drone_status(drone_id: str) -> Drone:
    # 여기서 실제로 드론 상태 정보를 가져오는 로직을 구현해야 합니다.
    # 예를 들어, 데이터베이스에서 드론 상태 정보를 조회하거나, 외부 API를 호출할 수 있습니다.
    # 현재는 테스트용으로 하드코딩된 데이터를 반환합니다.

    if Drone.drone_id == drone_id:
        drone = Drone(drone_id=drone_id)

    # 테스트용으로 하드코딩된 드론 상태 정보를 반환합니다.
    return drone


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
