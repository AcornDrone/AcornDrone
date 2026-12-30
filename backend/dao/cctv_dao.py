"""API-04,07,08. 촬영 시각 내림차순으로 첫 두 장과 다음 조회 위치를 제공한다."""
from schema.cctv_schemas import AreaSummary, CCTVImage, CCTVResponse, DroneSummary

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
            SELECT f.*,p.rn,p.img_count,p.orig_id,p.cap_dt AS capture_time,p.orig_path AS video_url,p.det_path AS result_url,
             p.clean_path AS restored_url
            FROM fleet f LEFT JOIN frames p ON f.drone_id=p.drone_id AND p.rn<=2 ORDER BY f.drone_id,p.rn"""
        rows = query(conn, sql, {} if drone_id is None else {"did": drone_id})
        screens = {}
        for row in rows:
            did = row["drone_id"]
            seq = row.pop("rn")
            if did not in screens:
                screens[did] = row
                row["status"] = row.pop("status_code")
                row["drone"] = {
                    k: row[k] for k in ("drone_id", "sector", "battery", "altitude")
                }
                row["drone"]["status"] = row.pop("status_name")
                row["area"] = None
                if row["area_id"] is not None:
                    row["area"] = {
                        "area_id": row["area_id"],
                        "area_name": row["sector"],
                        "img_count": row["img_count"] or 0,
                        "items": [],
                        "next_after": None,
                    }
            if seq is not None:
                area = screens[did]["area"]
                area["items"].append(
                    {
                        "seq": seq,
                        "orig_id": row["orig_id"],
                        "original_url": row["video_url"],
                        "restored_url": row["restored_url"],
                        "detected_url": row["result_url"],
                    }
                )
                area["next_after"] = seq if seq < area["img_count"] else None
        return list(screens.values())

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

    @staticmethod
    def select_images(conn, area_id):
        sql = """
        SELECT *
        FROM (
            SELECT ROW_NUMBER() OVER (
                        ORDER BY i.cap_dt DESC, i.orig_id DESC
                    ) AS seq,
                    i.orig_id,
                    i.orig_path  AS original_url,
                    i.clean_path AS restored_url,
                    i.det_path   AS detected_url,
                    i.cap_dt,
                    COUNT(*) OVER () AS img_count
                FROM image i
                WHERE i.area_id = :area_id
            )
        WHERE seq <= 2
        ORDER BY seq
        """
        return query(conn, sql, {"area_id": area_id})

    @staticmethod
    def select_drones(conn):
        """CCTV에 배치할 전체 드론과 배치된 작전지 조회"""
        sql = """
            SELECT d.drone_id, d.drone_name, d.status,
                   a.area_id, c.area_name
            FROM drone d
            LEFT JOIN area a
            ON a.drone_id = d.drone_id AND a.del_yn = 'N'
            LEFT JOIN area_code c
            ON c.area_id = a.area_id
            WHERE d.del_yn = 'N'
            ORDER BY d.drone_name
        """
        return query(conn, sql)


# 기존 import 호환 별칭
CCTVDAO2 = CCTVDAO


def get_area_images(conn, area_id: int, after: int = 0, limit: int = 10) -> list[CCTVImage]:
    rows = CCTVDAO().get_images(conn, area_id, after, limit)
    return [CCTVImage.model_validate(row) for row in rows]


def _screens_for_response(conn, limit: int):
    if type(limit) is not int or limit < 1:
        raise ValueError("limit은 양의 정수여야 합니다.")
    return CCTVDAO().get_drones(conn)[: min(limit, 4)]


def _area_model(area: dict | None) -> AreaSummary | None:
    if area is None:
        return None
    images = [CCTVImage.model_validate(frame) for frame in area["items"]]
    return AreaSummary(
        area_id=area["area_id"],
        area_name=area["area_name"],
        img_count=area["img_count"],
        items=images,
        next_after=area["next_after"],
    )


def area_summary(area: dict | None) -> dict | None:
    """기존 서비스용 사전 형식."""
    model = _area_model(area)
    return None if model is None else model.model_dump()


def drone_summary(row: dict) -> dict:
    return {
        "drone_id": row["drone_id"],
        "drone_name": row["drone_name"],
        "status": row["status"],
        "area": area_summary(row["area"]),
    }


def get_drones(conn, limit: int = 4) -> list[DroneSummary]:
    """서비스가 순회할 드론 목록. 중첩 객체와 원본 식별자를 검증한다."""
    return [
        DroneSummary(
            drone_id=row["drone_id"],
            drone_name=row["drone_name"],
            area=_area_model(row["area"]),
            status=row["status"],
        )
        for row in _screens_for_response(conn, limit)
    ]


def get_cctvs(conn, limit: int = 4) -> dict:
    """기존 호출용. DB 식별자는 원문을 유지한다."""
    return {"drones": [drone_summary(row) for row in _screens_for_response(conn, limit)]}


def get_cctv_response(conn, limit: int = 4) -> CCTVResponse:
    """cctv_service.get_cctvs의 단일 응답."""
    return CCTVResponse(drones=get_drones(conn, limit))


def get_cctv_responses(conn, limit: int = 4) -> list[CCTVResponse]:
    """router/cctv.py의 목록 응답. 화면 하나에 최대 4대."""
    return [get_cctv_response(conn, limit)]