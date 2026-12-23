"""대시보드. 탐지 건수는 박스 단위이며 고유 객체 수와 구분한다."""

from ._db import query
from .cctv_dao import CCTVDAO


class DashboardDAO(CCTVDAO):  # (가칭)
    def get_dashboard(self, conn, drone_id):
        item = self.get_drone(conn, drone_id)
        if item is not None:
            item["input_url"] = item["video_url"]
        return item

    def get_graph(self, conn, drone_id):
        screen = self.get_drone(conn, drone_id)
        if screen is None:
            return None
        rows = query(
            conn,
            """SELECT TRUNC(i.cap_dt,'HH24') AS bucket,o.obj_name,COUNT(*) AS cnt
          FROM area a JOIN image i ON i.area_id=a.area_id
          JOIN detection t ON t.orig_id=i.orig_id JOIN object_code o ON t.obj_cls=o.obj_cls
          WHERE a.drone_id=:did AND a.area_id=:aid AND a.del_yn='N'
          GROUP BY TRUNC(i.cap_dt,'HH24'),o.obj_name ORDER BY bucket,o.obj_name""",
            {"did": drone_id, "aid": screen["area_id"]},
        )
        times = list(dict.fromkeys(r["bucket"] for r in rows))
        values = {(r["bucket"], r["obj_name"]): r["cnt"] for r in rows}
        series = [
            {"label": k, "counts": [values.get((t, k), 0) for t in times]}
            for k in [
                o["obj_name"]
                for o in query(
                    conn, "SELECT obj_name FROM object_code ORDER BY obj_cls"
                )
            ]
        ]
        return {
            "drone_id": drone_id,
            "result_url": screen["result_url"],
            "times": times,
            "series": series,
            "graph_data": {"time": times, "series": series},
        }
