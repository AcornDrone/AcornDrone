from core.database import DBConnection
from dao.cctv_dao import CCTVDAO
from schema.cctv_schemas import *


def get_cctvs2() -> CCTVResponse:
    """CCTV 화면에 표시할 기체 목록 조회"""
    with DBConnection.get_connection() as conn:
        cctvs = CCTVDAO.get_cctvs(conn, limit=4)

    # 조회 결과가 없으면 빈 기체 목록 반환
    if cctvs is None:
        return CCTVResponse(drones=[])

    return cctvs



def get_cctvs() -> CCTVResponse:
    drones = []
    if drones is None:
        return CCTVResponse(drones=[])
    
    return CCTVResponse(drones=[])

def _get_drone() -> DroneSummary:
    
    
    return DroneSummary(
        drone_id=None,
        drone_name=None,
        area=None,
        status=None
    )
    
def _build_area() -> AreaSummary:
    images=[]
    
    images.append(_build_image())
    
    return AreaSummary(
        area_id=None,
        area_name=None,
        img_count=None,        
        items=[],
        next_after=None
    )
    
def _build_image() -> CCTVImage:
    
    
    return CCTVImage(
        area_seq=None,
        orig_id=None,
        original_url=None,
        restored_url=None,
        detected_url=None
    )