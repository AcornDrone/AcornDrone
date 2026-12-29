    
from core.database import DBConnection
from dao import execute, one
from dao.cctv_dao import CCTVDAO
from dao.dashboard_dao import DashboardDAO
from datetime import datetime, timedelta
from service.dashboard_service import _build_dashboard, get_graph

from contextlib import nullcontext

with DBConnection.get_connection() as conn:
    try:
        execute(
            conn,
            """INSERT INTO image
               (orig_id, area_id, orig_path, clean_path, det_path)
               VALUES ('test0001', 1, '/o.jpg', '/c.jpg', '/d.jpg')""",
        )
        print("사용 현황:", DashboardDAO.select_usage(conn))

        drone = DashboardDAO.select_main_drone(conn, "f415752514d94552")
        print("메인 드론:", drone)
        print("이미지:", CCTVDAO.select_images(conn, drone["area_id"]))
        print("없는 드론:", DashboardDAO.select_main_drone(conn, "missing"))
        print("메인 화면:", _build_dashboard(conn, drone).model_dump(mode="json"))
        no_area = {**drone, "area_id": None}   # 작전지가 없다고 가정
        print("작전지 없음:", _build_dashboard(conn, no_area).model_dump(mode="json"))
    finally:
        conn.rollback()   # 넣은 샘플을 취소
        
    

# 이미지 11장의 Soldier 수. 가장 오래된 첫 장(9명)은 빠져야 한다
soldiers = [9, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1]
start = datetime.now().replace(microsecond=0)

get_connection = DBConnection.get_connection   # 원래 연결 함수를 보관

with DBConnection.get_connection() as conn:
    try:
        for n, count in enumerate(soldiers):
            orig_id = f"test{n:04d}"
            execute(
                conn,
                """INSERT INTO image
                   (orig_id, area_id, orig_path, clean_path, det_path, cap_dt)
                   VALUES (:orig_id, 1, '/o.jpg', '/c.jpg', '/d.jpg', :cap_dt)""",
                orig_id=orig_id,
                cap_dt=start + timedelta(seconds=5 * n),
            )
            for _ in range(count):
                execute(
                    conn,
                    """INSERT INTO detection
                       (orig_id, obj_cls, wet_cls, confidence, mAP, f1_score,
                        x1, y1, x2, y2)
                       VALUES (:orig_id, 4, 0, 0.9, 0.5, 0.5, 10, 10, 50, 50)""",
                    orig_id=orig_id,
                )

        # get_graph가 샘플이 든 연결을 쓰게 한다. nullcontext는 연결을 닫지 않고 빌려주기만 한다
        DBConnection.get_connection = lambda: nullcontext(conn)
        graph = get_graph("f415752514d94552")
        print("times:", graph.times)
        for item in graph.series:
            print(item)
    finally:
        DBConnection.get_connection = get_connection   # 원래 연결 함수로 되돌림
        conn.rollback()   # 넣은 샘플을 취소

with DBConnection.get_connection() as conn:
    print("남은 샘플:", one(conn, "SELECT COUNT(*) AS cnt FROM image WHERE orig_id LIKE 'test%'"))


with DBConnection.get_connection() as conn:
    print(DashboardDAO.select_usage(conn))
    