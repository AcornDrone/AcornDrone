from core.database import DBConnection
from dao.dashboard_dao import DashboardDAO
from fastapi import HTTPException
from schema.dashboard_schemas import DashboardResponse, GraphResponse, UsageResponse, GraphSeries
import oracledb
from dao.cctv_dao import CCTVDAO
from service.cctv_service import _build_drone

from datetime import timedelta, timezone
KST = timezone(timedelta(hours=9))
INTERVAL_SEC = 5

def get_dashboard(drone_id: str) -> DashboardResponse:
    """대시보드 메인 드론 화면 조회"""
    try:
        with DBConnection.get_connection() as conn:
            drone = DashboardDAO.select_main_drone(conn, drone_id)
            if drone is None:
                raise HTTPException(status_code=404, detail="기체를 찾을 수 없습니다.")
            return _build_dashboard(conn, drone)
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")

def _build_dashboard(conn, drone):
    summary = _build_drone(conn, drone)
    capture_time=None
    images = CCTVDAO.select_images(conn, drone["area_id"])
    if images:
        capture_time = images[0]["cap_dt"].replace(tzinfo=KST)
    return DashboardResponse(
        drone_id=summary.drone_id,
        drone_name=summary.drone_name,
        status=summary.status,
        area=summary.area,
        capture_time=capture_time
    )
    
#setInterval(loadDashboard, 5000);   // 5초마다 API 호출 -> front에서
def get_graph(drone_id):
    """최근 이미지 10장의 경과 시간별 탐지 그래프 조회"""
    try:
        with DBConnection.get_connection() as conn:
            drone = DashboardDAO.select_main_drone(conn, drone_id)
            if drone is None:
                raise HTTPException(status_code=404, detail="기체를 찾을 수 없습니다.")
            
            rows = DashboardDAO.select_graph(conn, drone["area_id"])
            objects = DashboardDAO.select_objects(conn)
            images = {}
            for row in rows:
                images[row["orig_id"]] = row["cap_dt"]
            times = []
            for cap_dt in images.values():
                first_dt = rows[0]["cap_dt"]
                times.append(int((cap_dt - first_dt).total_seconds()) + INTERVAL_SEC)
                
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")
    
    return GraphResponse(
        drone_id=drone["drone_id"],
        times=times,
        series=_build_series(objects,rows, images)
    )

def _build_series(objects, rows, images):
    """x축: 이미지(시간), y축: 객체 개수, 객체마다 그래프를 만들고 객체가 없으면 0으로 표시"""
    counts = {}
    for row in rows:
        counts[(row["obj_cls"], row["orig_id"])] = row["cnt"]
        
    series = []
    for obj in objects:
        series.append(GraphSeries(
            label=obj["obj_name"],
            counts=[counts.get((obj["obj_cls"], orig_id), 0) for orig_id in images]
        ))
    return series

def get_active_count() -> UsageResponse:
    """전체 드론의 사용·미사용 현황 조회"""
    try:
        with DBConnection.get_connection() as conn:
            usage = DashboardDAO.select_usage(conn)
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")

    return usage