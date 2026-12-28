

import oracledb
from fastapi import HTTPException

from core.database import DBConnection
from dao.dashboard_dao import DashboardDAO
from dao.drone_dao import DroneDAO
from schema.cctv_schemas import DroneSummary
from service.cctv_service import _build_drone
from schema.drone_schemas import ChangeAreaRequest
# 404
def change_areas(drone_id, request: ChangeAreaRequest)->DroneSummary:
    """드론 작전지 변경"""
    try:
        with DBConnection.get_connection() as conn:
            # drone_id 검증
            if DashboardDAO.select_main_drone(conn, drone_id) is None:
                raise HTTPException(status_code=404, detail="기체를 찾을 수 없습니다.")
            
            # area_id 검증
            area = DroneDAO.select_area(conn, request.area_id)
            if area is None:
                raise HTTPException(status_code=404, detail="작전지를 찾을 수 없습니다.")
            
            # area_id에 있는 drone_id 확인 a.area_id, c.area_name, a.drone_id
            if area["drone_id"] == drone_id:
                pass
            elif area["drone_id"] == None:
                DroneDAO.clear_area(conn, drone_id)
                if DroneDAO.update_area(conn, drone_id, request.area_id) == 0:
                    raise HTTPException(status_code=409, detail="이미 배치된 드론이 존재합니다.")
            else:
                raise HTTPException(status_code=409, detail="이미 배치된 드론이 존재합니다.")
            
            conn.commit()
            
            drone = DashboardDAO.select_main_drone(conn, drone_id)
            return _build_drone(conn, drone)
                      
    
    except oracledb.Error:
        raise HTTPException(status_code=503, detail="DB 처리에 실패했습니다.")
    
        