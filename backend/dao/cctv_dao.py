"""API-09~12. 최신 프레임과 그 프레임의 최신 복원 결과를 선택한다."""

from ._db import query
from .drone_dao import DroneDAO


class CCTVDAO(DroneDAO):  # (가칭)
    def _screens(self, conn, drone_id=None):
        clause = "" if drone_id is None else " AND d.drone_id=:did"
        sql = f"""WITH fleet AS ({self._sql(conn)} {clause}),
            frames AS (
              SELECT a.drone_id,i.orig_id,i.orig_path,i.det_path,i.cap_dt,
              ROW_NUMBER() OVER(PARTITION BY a.drone_id ORDER BY i.cap_dt DESC,i.orig_id DESC) AS rn
              FROM area a JOIN image i ON i.area_id=a.area_id
              WHERE a.del_yn='N' AND a.drone_id IS NOT NULL
              AND a.area_id=(SELECT MIN(b.area_id) FROM area b
                  WHERE b.drone_id=a.drone_id AND b.del_yn='N')
            )
            SELECT f.*,p.cap_dt AS capture_time,p.orig_path AS video_url,p.det_path AS result_url,
             (SELECT MAX(t.clean_path) KEEP(DENSE_RANK LAST ORDER BY t.det_dt,t.det_id)
              FROM detection t WHERE t.orig_id=p.orig_id) AS restored_url
            FROM fleet f LEFT JOIN frames p ON f.drone_id=p.drone_id AND p.rn=1 ORDER BY f.drone_id"""
        rows = query(conn, sql, {} if drone_id is None else {"did": drone_id})
        for row in rows:
            row["drone"] = {
                k: row.pop(k)
                for k in ("drone_id", "sector", "status", "battery", "altitude")
            }
        return rows

    def get_drones(self, conn):
        return self._screens(conn)

    def get_drone(self, conn, drone_id):
        if not drone_id:
            raise ValueError("drone_id 필수")
        rows = self._screens(conn, drone_id)
        return rows[0] if rows else None

    def get_details(self, conn, drone_id):
        r = self.get_drone(conn, drone_id)
        if r is not None:
            return {"original_url": r["video_url"], "current_url": r["result_url"]}

    def get_cctv_slots(self, conn):
        screens = self.get_drones(conn)[:4]
        slots = []
        for idx in range(4):
            r = screens[idx] if idx < len(screens) else None
            path = r["video_url"] if r else None
            slots.append(
                {
                    "slot_id": idx + 1,
                    "drone_id": r["drone"]["drone_id"] if r else None,
                    "status": ("ACTIVE" if path else "NO_SIGNAL")
                    if r
                    else "UNASSIGNED",
                    "env_img_url": path,
                }
            )
        return {"slots": slots}


CctvDAO = CCTVDAO  # (가칭)
