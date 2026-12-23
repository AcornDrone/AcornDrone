"""API-06~09,13,28,29. 실제 기체 제어 없이 DB의 데모 배치를 변경한다."""

from uuid import uuid4

from ._db import execute, has_column, one, query, require


class DroneDAO:  # (가칭)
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

    def get_all(self, conn):
        return query(conn, self._sql(conn) + " ORDER BY d.drone_id")

    def get_drone_status(self, conn, drone_id):
        return one(conn, self._sql(conn) + " AND d.drone_id=:did", did=drone_id)

    do_select_one = get_drone_status

    def get_active_count(self, conn):
        return one(
            conn,
            """SELECT COUNT(CASE WHEN status IN (1,2) THEN 1 END) AS active,
            COUNT(CASE WHEN status=0 THEN 1 END) AS idle FROM drone WHERE del_yn='N'""",
        )

    def _assign(self, conn, drone_id, zone_id):
        # 잠금 순서를 통일하고 기존 배치 확인 후에만 이동한다.
        rows = query(
            conn,
            """SELECT area_id,drone_id FROM area WHERE del_yn='N'
            AND (area_id=:z OR drone_id=:did) ORDER BY area_id FOR UPDATE""",
            {"z": zone_id, "did": drone_id},
        )
        target = next((r for r in rows if r["area_id"] == zone_id), None)
        if not target:
            raise LookupError("구역이 없습니다.")
        if target["drone_id"] not in (None, drone_id):
            raise ValueError("다른 기체가 배정된 구역입니다.")
        execute(
            conn,
            "UPDATE area SET drone_id=NULL WHERE drone_id=:did AND area_id<>:z",
            did=drone_id,
            z=zone_id,
        )
        if not execute(
            conn,
            """UPDATE area SET drone_id=:did WHERE area_id=:z
            AND del_yn='N' AND (drone_id IS NULL OR drone_id=:did)""",
            did=drone_id,
            z=zone_id,
        ):
            raise ValueError("구역 충돌")
        result = self.get_drone_status(conn, drone_id)
        frame = one(
            conn,
            """SELECT orig_path FROM image WHERE area_id=:z
            ORDER BY cap_dt DESC, orig_id DESC FETCH FIRST 1 ROW ONLY""",
            z=zone_id,
        )
        result["altitude_m"] = result["altitude"]
        result["video_url"] = frame["orig_path"] if frame else None
        return result

    def update_demo_zone(self, conn, drone_id, zone_id):
        if not one(
            conn,
            "SELECT drone_id FROM drone WHERE drone_id=:did AND del_yn='N' FOR UPDATE",
            did=drone_id,
        ):
            return None
        return self._assign(conn, drone_id, zone_id)

    change_demo_zone = update_demo_zone

    def insert(
        self, conn, serial_no, zone_id, specs, *, drone_id=None, drone_name=None
    ):
        require(conn, "drone", "serial_no")
        if not serial_no or not specs:
            raise ValueError("serial_no, specs 필수")
        if drone_id is None:
            # 팀의 CHAR(16) 시드 데이터와 같은 UUID4 앞 16자리
            drone_id = uuid4().hex[:16]
        if (
            not isinstance(drone_id, str)
            or len(drone_id) != 16
            or any(ch not in "0123456789abcdefABCDEF" for ch in drone_id)
        ):
            raise ValueError("drone_id는 16자리 16진수 문자열이어야 합니다.")
        execute(
            conn,
            """INSERT INTO drone(drone_id,drone_name,serial_no,specs)
            VALUES(:did,:nm,:sn,:specs)""",
            did=drone_id,
            nm=drone_name or drone_id,
            sn=serial_no,
            specs=specs,
        )
        return self._assign(conn, drone_id, zone_id)

    def delete_by_id(self, conn, drone_id):
        row = one(
            conn,
            "SELECT status FROM drone WHERE drone_id=:did AND del_yn='N' FOR UPDATE",
            did=drone_id,
        )
        if not row:
            return 0
        if row["status"] != 0 or one(
            conn,
            "SELECT 1 AS used_flag FROM area WHERE drone_id=:did AND del_yn='N'",
            did=drone_id,
        ):
            raise ValueError("사용 중이거나 구역에 연결된 기체입니다.")
        return execute(
            conn, "UPDATE drone SET del_yn='Y' WHERE drone_id=:did", did=drone_id
        )

    do_save, do_delete = insert, delete_by_id
