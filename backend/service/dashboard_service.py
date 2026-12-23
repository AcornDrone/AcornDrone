from core.database import DBConnection
from dao import drone_dao
from fastapi import HTTPException
from schema.dashboard_schemas import DashboardResponse, UsageResponse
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


def get_graph(drone_id: str) -> dict:
    # 여기서 실제로 그래프 데이터를 가져오는 로직을 구현해야 합니다.
    # 예를 들어, 데이터베이스에서 그래프 데이터를 조회하거나, 외부 API를 호출할 수 있습니다.
    # 현재는 테스트용으로 하드코딩된 데이터를 반환합니다.

    if Drone.drone_id == drone_id:
        drone = Drone(drone_id=drone_id)

    # 테스트용으로 하드코딩된 그래프 데이터를 반환합니다.
    graph_data = {
        "time": ["2024-01-01 00:00", "2024-01-01 01:00", "2024-01-01 02:00"],
    }

    return {
        "drone_id": drone_id,
        "result_url": f"https://example.com/results/{drone_id}.mp4",
        "graph_data": graph_data,
    }


def get_active_count() -> UsageResponse:
    with DBConnection.get_connection() as conn:
        usage = drone_dao.get_usage_counts(conn)

    # 집계 결과가 없으면 0건 응답
    if usage is None:
        return UsageResponse(active=0, idle=0)

    return usage
