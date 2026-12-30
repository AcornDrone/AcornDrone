from core.database import DBConnection
from dao.cctv_dao import CCTVDAO
from schema.cctv_schemas import *

import oracledb
from fastapi import HTTPException

def get_cctvs() -> CCTVResponse:
    """CCTV 화면에 표시할 기체 목록 조회"""
    try:
        with DBConnection.get_connection() as conn:
            rows = CCTVDAO.select_drones(conn)
            drones = [_build_drone(conn, row) for row in rows]
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")
    
    return CCTVResponse(drones=drones)

def _build_drone(conn, drone) -> DroneSummary:
    area = None
    if drone["area_id"] is not None:
        area = _build_area(conn, drone)

    return DroneSummary(
        drone_id=drone["drone_id"],
        drone_name=drone["drone_name"],
        area=area,
        status=drone["status"],
    )

    
def _build_area(conn, drone) -> AreaSummary:
    rows = CCTVDAO.select_images(conn, drone["area_id"])
    
    img_count = 0
    next_after = None
    
    if rows:
        img_count = rows[0]["img_count"]
        last_seq = rows[-1]["seq"]
        if last_seq < img_count:
            next_after = last_seq
    
    return AreaSummary(
        area_id=drone["area_id"],
        area_name=drone["area_name"],
        img_count=img_count,
        items=[_build_image(row) for row in rows],
        next_after=next_after
    )
    
def _build_image(row) -> CCTVImage:
    return CCTVImage(
        seq=row["seq"],
        orig_id=row["orig_id"],
        original_url=row["original_url"],
        restored_url=row["restored_url"],
        detected_url=row["detected_url"],
    )