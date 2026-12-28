from core.database import DBConnection
from dao import drone_dao
from fastapi import HTTPException
from schema.dashboard_schemas import DashboardResponse, GraphResponse, UsageResponse
import oracledb


def get_dashboard(drone_id: str) -> DashboardResponse:
    """대시보드 드론 메인 화면 조회"""
    try:
        with DBConnection.get_connection() as conn:
            dashboard = drone_dao.get_dashboard(conn, drone_id)
    except oracledb.Error as exc:
        raise HTTPException(status_code=503, detail="대시보드 데이터를 조회할 DB가 준비되지 않았습니다.") from exc

    # 미등록·삭제 기체는 404 응답
    if dashboard is None:
        raise HTTPException(status_code=404, detail="기체를 찾을 수 없습니다.")

    return dashboard


def get_graph(drone_id: str) -> GraphResponse:
    """드론의 시간별 탐지 그래프 조회"""
    try:
        with DBConnection.get_connection() as conn:
            graph = drone_dao.get_graph(conn, drone_id)
    except oracledb.Error as exc:
        raise HTTPException(status_code=503, detail="탐지 그래프 데이터를 조회할 DB가 준비되지 않았습니다.") from exc

    # 탐지 그래프 조회 결과가 없으면 404 응답
    if graph is None:
        raise HTTPException(status_code=404, detail="탐지 그래프를 찾을 수 없습니다.")

    return graph


def get_active_count() -> UsageResponse:
    """전체 드론의 사용·미사용 현황 조회"""
    try:
        with DBConnection.get_connection() as conn:
            usage = drone_dao.get_usage_counts(conn)
    except oracledb.Error as exc:
        raise HTTPException(status_code=503, detail="드론 사용 현황 데이터를 조회할 DB가 준비되지 않았습니다.") from exc

    # 집계 결과가 없으면 0건 응답
    if usage is None:
        return UsageResponse(active=0, idle=0)

    return usage