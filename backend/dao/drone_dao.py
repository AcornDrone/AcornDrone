"""API-04~06,08,24~28. 실제 기체 제어 없이 DB의 데모 배치를 변경한다."""

from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING
from uuid import uuid4

from schema.cctv_schemas import DroneSummary

from . import execute, has_column, one, query, require
from .cctv_dao import CCTVDAO, drone_summary

if TYPE_CHECKING:
    from schema.dashboard_schemas import DashboardResponse, GraphResponse, UsageResponse
    from schema.drone_schemas import ChangeAreaRequest

KST = timezone(timedelta(hours=9))


class DroneDAO(CCTVDAO):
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
        self,
        conn,
        serial_no,
        zone_id=None,
        specs=None,
        *,
        drone_id=None,
        drone_name=None,
    ):
        require(conn, "drone", "serial_no")
        if not serial_no:
            raise ValueError("serial_no 필수")
        if specs is not None:
            require(conn, "drone", "specs")
        if one(conn, "SELECT 1 AS found FROM drone WHERE serial_no=:sn", sn=serial_no):
            raise ValueError("이미 등록한 일련번호입니다.")
        if drone_id is None:
            # 팀의 CHAR(16) 시드 데이터와 같은 UUID4 앞 16자리
            drone_id = uuid4().hex[:16]
        if (
            not isinstance(drone_id, str)
            or len(drone_id) != 16
            or any(ch not in "0123456789abcdefABCDEF" for ch in drone_id)
        ):
            raise ValueError("drone_id는 16자리 16진수 문자열이어야 합니다.")
        fields = "drone_id,drone_name,serial_no"
        binds = ":did,:nm,:sn"
        params = {"did": drone_id, "nm": drone_name or drone_id, "sn": serial_no}
        if specs is not None:
            fields += ",specs"
            binds += ",:specs"
            params["specs"] = specs
        execute(conn, f"INSERT INTO drone({fields}) VALUES({binds})", **params)
        if zone_id is None:
            return self.get_drone_status(conn, drone_id)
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

    def get_dashboard(self, conn, drone_id):
        item = self.get_drone(conn, drone_id)
        if item is not None:
            item["input_url"] = item["video_url"]
        return item

    def get_graph(self, conn, drone_id, *, now=None):
        """탐지 일시(Oracle DATE, 한국 시각) 기준으로 현재 정시와 앞선 5개 정시를 집계한다."""
        screen = self.get_drone(conn, drone_id)
        if screen is None:
            return None
        now = now or datetime.now(KST)
        if now.tzinfo is not None:
            now = now.astimezone(KST).replace(tzinfo=None)
        start = now.replace(minute=0, second=0, microsecond=0) - timedelta(hours=5)
        times = [start + timedelta(hours=i) for i in range(6)]
        rows = query(
            conn,
            """
          SELECT TRUNC(t.det_dt,'HH24') AS bucket,t.obj_cls,COUNT(*) AS cnt
          FROM image i JOIN detection t ON t.orig_id=i.orig_id
          WHERE i.area_id=:aid AND t.det_dt>=:start_dt AND t.det_dt<=:end_dt
          GROUP BY TRUNC(t.det_dt,'HH24'),t.obj_cls""",
            {"aid": screen["area_id"], "start_dt": start, "end_dt": now},
        )
        values = {(r["bucket"], r["obj_cls"]): r["cnt"] for r in rows}
        series = [
            {
                "label": o["obj_name"],
                "counts": [values.get((t, o["obj_cls"]), 0) for t in times],
            }
            for o in query(
                conn, "SELECT obj_cls,obj_name FROM object_code ORDER BY obj_cls"
            )
        ]
        times = [t.replace(tzinfo=KST) for t in times]
        return {
            "drone_id": drone_id,
            "result_url": screen["result_url"],
            "times": times,
            "series": series,
            "graph_data": {"time": times, "series": series},
        }


def get_dashboard(conn, drone_id):
    row = DroneDAO().get_dashboard(conn, drone_id)
    if row is None:
        return None
    stamp = row["capture_time"]
    if isinstance(stamp, datetime) and stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=KST)
    return {**drone_summary(row), "capture_time": stamp}


def change_areas(conn, drone_id, area_id):
    """배치 변경 후 DroneSummary 반환. 커밋은 서비스에서 수행한다."""
    dao = DroneDAO()
    if dao.update_demo_zone(conn, drone_id, area_id) is None:
        return None
    return drone_summary(dao.get_drone(conn, drone_id))


def get_graph(conn, drone_id, *, now=None):
    row = DroneDAO().get_graph(conn, drone_id, now=now)
    if row is None or not row["series"]:
        return None
    return {k: row[k] for k in ("drone_id", "times", "series")}


def get_usage_counts(conn):
    return DroneDAO().get_active_count(conn)


get_active_count = get_usage_counts


# 대시보드 스키마는 호출 시에만 로드해 다른 DAO의 import와 분리한다.
def get_dashboard_model(conn, drone_id: str) -> "DashboardResponse | None":
    from schema.dashboard_schemas import DashboardResponse

    row = get_dashboard(conn, drone_id)
    if row is None:
        return None
    return DashboardResponse(
        drone_id=row["drone_id"],
        drone_name=row["drone_name"],
        status=row["status"],
        areas=row["area"],
        capture_time=row["capture_time"],
    )


def get_graph_model(conn, drone_id: str, *, now=None) -> "GraphResponse | None":
    from schema.dashboard_schemas import GraphResponse

    row = get_graph(conn, drone_id, now=now)
    return None if row is None else GraphResponse.model_validate(row)


def get_usage_model(conn) -> "UsageResponse":
    from schema.dashboard_schemas import UsageResponse

    return UsageResponse.model_validate(get_usage_counts(conn))


def change_areas_model(
    conn, drone_id: str, request: "ChangeAreaRequest | int | dict"
) -> DroneSummary | None:
    """ChangeAreaRequest 검증 후 변경한다. 반환 검증 실패 시 호출 서비스가 롤백한다."""
    from typing import Annotated

    # Router는 request.area_id를 정수로 전달한다. 변경 전에 응답으로 표현할 수 있는 ID인지 확인한다.
    from pydantic import TypeAdapter
    from schema.drone_schemas import ChangeAreaRequest

    TypeAdapter(
        Annotated[str, *DroneSummary.model_fields["drone_id"].metadata]
    ).validate_python(drone_id)
    if type(request) is int:
        request = {"area_id": request}
    data = ChangeAreaRequest.model_validate(request)
    row = change_areas(conn, drone_id, data.area_id)
    return None if row is None else DroneSummary.model_validate(row)


class AreaDAO:
    def _sql(self, conn):
        media = "a.media_id" if has_column(conn, "area", "media_id") else "NULL"
        return f"""SELECT a.area_id,a.area_id AS zone_id,c.area_name,c.area_name AS name,a.area_info,{media} AS media_id
            FROM area a JOIN area_code c ON a.area_id=c.area_id WHERE a.del_yn='N'"""

    def find_all(self, conn):
        return query(conn, self._sql(conn) + " ORDER BY a.area_id")

    def _get(self, conn, zone_id):
        return one(conn, self._sql(conn) + " AND a.area_id=:z", z=zone_id)

    def insert(self, conn, name, media_id=None, *, area_info=None, area_id=None):
        if not name:
            raise ValueError("작전지명 필수")
        if media_id is not None:
            require(conn, "area", "media_id")
        if area_id is None:
            # 확장 시퀀스가 없는 기본 ERD에서는 호출자가 코드 번호를 지정할 수 있다.
            area_id = one(conn, "SELECT area_code_seq.NEXTVAL AS num FROM dual")["num"]
        if type(area_id) is not int or not 1 <= area_id <= 999:
            raise ValueError("작전지 번호는 1~999")
        execute(
            conn,
            "INSERT INTO area_code(area_id,area_name) VALUES(:z,:n)",
            z=area_id,
            n=name,
        )
        if media_id is None:
            execute(
                conn,
                "INSERT INTO area(area_id,area_info) VALUES(:z,:info)",
                z=area_id,
                info=area_info,
            )
        else:
            execute(
                conn,
                "INSERT INTO area(area_id,area_info,media_id) VALUES(:z,:info,:m)",
                z=area_id,
                info=area_info,
                m=media_id,
            )
        return self._get(conn, area_id)

    def update(self, conn, zone_id, name=None, media_id=None, *, area_info=None):
        if name is media_id is area_info is None:
            raise ValueError("수정할 값이 없습니다.")
        if media_id is not None:
            require(conn, "area", "media_id")
        if not one(
            conn,
            "SELECT area_id FROM area WHERE area_id=:z AND del_yn='N' FOR UPDATE",
            z=zone_id,
        ):
            return None
        if name is not None:
            execute(
                conn,
                "UPDATE area_code SET area_name=:n WHERE area_id=:z",
                n=name,
                z=zone_id,
            )
        if media_id is not None:
            execute(
                conn,
                "UPDATE area SET media_id=:m WHERE area_id=:z",
                m=media_id,
                z=zone_id,
            )
        if area_info is not None:
            execute(
                conn,
                "UPDATE area SET area_info=:info WHERE area_id=:z",
                info=area_info,
                z=zone_id,
            )
        return self._get(conn, zone_id)

    def delete_by_id(self, conn, zone_id):
        row = one(
            conn,
            "SELECT drone_id FROM area WHERE area_id=:z AND del_yn='N' FOR UPDATE",
            z=zone_id,
        )
        if row is None:
            return 0
        if row["drone_id"] is not None:
            raise ValueError("기체가 배정된 구역입니다.")
        return execute(
            conn,
            "UPDATE area SET del_yn='Y' WHERE area_id=:z AND drone_id IS NULL",
            z=zone_id,
        )


# 관리자 서비스용. 인증과 트랜잭션은 호출자가 담당한다.
create_drone = DroneDAO().insert
delete_drone = DroneDAO().delete_by_id
get_demo_zones = AreaDAO().find_all
create_demo_zones = AreaDAO().insert


def _zone_number(zone_id: str | int) -> int:
    if isinstance(zone_id, str) and zone_id.isascii() and zone_id.isdecimal():
        zone_id = int(zone_id)
    if type(zone_id) is not int or not 1 <= zone_id <= 999:
        raise ValueError("작전지 번호는 1~999입니다.")
    return zone_id


def update_demo_zones(conn, zone_id, name=None, media_id=None, *, area_info=None):
    return AreaDAO().update(
        conn, _zone_number(zone_id), name, media_id, area_info=area_info
    )


def delete_demo_zones(conn, zone_id):
    return AreaDAO().delete_by_id(conn, _zone_number(zone_id))
