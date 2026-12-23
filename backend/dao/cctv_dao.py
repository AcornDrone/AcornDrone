"""API-09~12. 최신 프레임과 그 프레임의 최신 복원 결과를 선택한다."""

from . import has_column, query


class CCTVDAO:
    def _sql(self, conn, *, detailed=False):
        telemetry = (
            "d.battery,d.altitude"
            if has_column(conn, "drone", "battery")
            else "NULL AS battery,NULL AS altitude"
        )
        status_fields = (
            "d.drone_name,a.area_id,d.status AS status_code,s.status_name"
            if detailed
            else "s.status_name AS status"
        )
        return f"""SELECT d.drone_id,c.area_name AS sector,{status_fields},
            {telemetry}
            FROM drone d JOIN drone_status_code s ON d.status=s.status
            LEFT JOIN (SELECT drone_id,MIN(area_id) AS area_id FROM area
                       WHERE del_yn='N' GROUP BY drone_id) a ON d.drone_id=a.drone_id
            LEFT JOIN area_code c ON a.area_id=c.area_id WHERE d.del_yn='N'"""

    def _screens(self, conn, drone_id=None):
        clause = "" if drone_id is None else " AND d.drone_id=:did"
        sql = f"""WITH fleet AS ({self._sql(conn, detailed=True)} {clause}),
            frames AS (
              SELECT a.drone_id,i.orig_id,i.orig_path,i.clean_path,i.det_path,i.cap_dt,
              COUNT(*) OVER(PARTITION BY a.drone_id) AS img_count,
              ROW_NUMBER() OVER(PARTITION BY a.drone_id ORDER BY i.cap_dt DESC,i.orig_id DESC) AS rn
              FROM area a JOIN image i ON i.area_id=a.area_id
              WHERE a.del_yn='N' AND a.drone_id IS NOT NULL
              AND a.area_id=(SELECT MIN(b.area_id) FROM area b
                  WHERE b.drone_id=a.drone_id AND b.del_yn='N')
            )
            SELECT f.*,p.img_count,p.orig_id,p.cap_dt AS capture_time,p.orig_path AS video_url,p.det_path AS result_url,
             p.clean_path AS restored_url
            FROM fleet f LEFT JOIN frames p ON f.drone_id=p.drone_id AND p.rn=1 ORDER BY f.drone_id"""
        rows = query(conn, sql, {} if drone_id is None else {"did": drone_id})
        for row in rows:
            row["status"] = row.pop("status_code")
            row["drone"] = {
                k: row[k] for k in ("drone_id", "sector", "battery", "altitude")
            }
            row["drone"]["status"] = row.pop("status_name")
            row["area"] = None
            if row["area_id"] is not None:
                frames = []
                if row["orig_id"] is not None:
                    frames.append(
                        {
                            "seq": 1,
                            "orig_id": row["orig_id"],
                            "original_url": row["video_url"],
                            "restored_url": row["restored_url"],
                            "detected_url": row["result_url"],
                        }
                    )
                # 새 스키마의 itmes 철자와 표준 items 키를 함께 지원한다.
                row["area"] = {
                    "area_id": row["area_id"],
                    "area_name": row["sector"],
                    "img_count": row["img_count"] or 0,
                    "items": frames,
                    "itmes": frames,
                    "next_after": 1 if (row["img_count"] or 0) > 1 else None,
                }
        return rows

    def get_images(self, conn, area_id, after=0, limit=10):
        """최신 이미지부터 순번을 매긴다. 구역 접근 권한은 서비스가 확인한다."""
        if after < 0 or not 1 <= limit <= 50:
            raise ValueError("after는 0 이상, limit은 1~50이어야 합니다.")
        return query(
            conn,
            """SELECT * FROM (
            SELECT ROW_NUMBER() OVER (ORDER BY i.cap_dt DESC,i.orig_id DESC) AS seq,
                   i.orig_id,i.orig_path AS original_url,i.clean_path AS restored_url,
                   i.det_path AS detected_url
              FROM image i JOIN area a ON a.area_id=i.area_id
             WHERE i.area_id=:aid AND a.del_yn='N')
             WHERE seq>:first_seq AND seq<=:last_seq ORDER BY seq""",
            {"aid": area_id, "first_seq": after, "last_seq": after + limit},
        )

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
            return {
                "drone_id": drone_id,
                "area_id": r["area_id"],
                "orig_id": r["orig_id"],
                "original_url": r["video_url"],
                "restored_url": r["restored_url"],
                "detected_url": r["result_url"],
                "current_url": r["result_url"],
            }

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


CctvDAO = CCTVDAO


def get_cctvs(conn, limit=4):
    """hyn CCTVResponse에 맞춰 배치되지 않은 기체도 포함한다."""
    if type(limit) is not int or limit < 1:
        raise ValueError("limit은 양의 정수여야 합니다.")
    rows = CCTVDAO().get_drones(conn)
    fields = ("drone_id", "drone_name", "status", "area")
    return {"drones": [{key: row[key] for key in fields} for row in rows[:limit]]}
