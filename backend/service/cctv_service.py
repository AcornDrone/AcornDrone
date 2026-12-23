from core.database import DBConnection
from dao import cctv_dao
from schema.cctv_schemas import CCTVResponse


def get_cctvs() -> CCTVResponse:
    """CCTV 화면에 표시할 기체 목록 조회"""
    with DBConnection.get_connection() as conn:
        cctvs = cctv_dao.get_cctvs(conn, limit=4)

    # 조회 결과가 없으면 빈 기체 목록 반환
    if cctvs is None:
        return CCTVResponse(drones=[])

    return cctvs
