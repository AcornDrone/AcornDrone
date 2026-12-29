from core.database import DBConnection
from dao.cctv_dao import CCTVDAO
from dao import execute
from service.cctv_service import _build_drone

with DBConnection.get_connection() as conn:
    for row in CCTVDAO.select_drones(conn):
        print(row)


with DBConnection.get_connection() as conn:
    try:
        for n in (1, 2, 3):   # 1번이 가장 최근 사진
            execute(
                conn,
                """INSERT INTO image
                   (orig_id, area_id, orig_path, clean_path, det_path, cap_dt)
                   VALUES (:oid, 1, :orig, :clean, :det, SYSDATE - :h / 24)""",
                oid=f"test000{n}",
                orig=f"/demo/images/test000{n}-original.jpg",
                clean=f"/demo/images/test000{n}-restored.jpg",
                det=f"/demo/images/test000{n}-detected.jpg",
                h=n,
            )

        print("1번 작전지:")
        for row in CCTVDAO.select_images(conn, 1):
            print(row)
        print("2번 작전지:", CCTVDAO.select_images(conn, 2))
    
        
        drone = CCTVDAO.select_drones(conn)[0]
        print(_build_drone(conn, drone).model_dump())   # 이미지 있음
        drone["area_id"] = None                         # 작전지가 없다고 가정
        print(_build_drone(conn, drone).model_dump())   # 미할당
    
    finally:
        conn.rollback()   # 넣은 샘플을 취소