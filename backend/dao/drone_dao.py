"""API-04~06,08,24~28. 실제 기체 제어 없이 DB의 데모 배치를 변경한다."""

from typing import TYPE_CHECKING
from uuid import uuid4

from schema.cctv_schemas import DroneSummary

from . import dashboard_dao, execute, has_column, one, query, require
from .cctv_dao import CCTVDAO, drone_summary

if TYPE_CHECKING:
    from schema.drone_schemas import ChangeAreaRequest

KST = dashboard_dao.KST


class DroneDAO(CCTVDAO):
    @staticmethod
    def select_area(conn, area_id):
        return one(
            conn,
            """SELECT a.area_id, c.area_name, a.drone_id
               FROM area a
               JOIN area_code c ON a.area_id = c.area_id
               WHERE a.area_id = :area_id AND a.del_yn = 'N'""",
            area_id=area_id,
        )

    @staticmethod
    def clear_area(conn, drone_id):
        return execute(
            conn,
            "UPDATE area SET drone_id = NULL WHERE drone_id = :drone_id AND del_yn = 'N'",
            drone_id=drone_id,
        )

    @staticmethod
    def update_area(conn, drone_id, area_id):
        return execute(
            conn,
            """UPDATE area SET drone_id = :drone_id
               WHERE area_id = :area_id AND del_yn = 'N' AND drone_id IS NULL""",
            drone_id=drone_id,
            area_id=area_id,
        )

    def get_all(self, conn):
        return query(conn, self._sql(conn) + " ORDER BY d.drone_id")

    def get_drone_status(self, conn, drone_id):
        return one(conn, self._sql(conn) + " AND d.drone_id=:did", did=drone_id)

    do_select_one = get_drone_status

    def get_active_count(self, conn):
        return dashboard_dao.get_active_count(conn)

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
            # db/01_drone_db.sql RAW(16) 기준 32자리 16진수 UUID
            drone_id = uuid4().hex
        if (
            not isinstance(drone_id, str)
            or len(drone_id) != 32
            or any(ch not in "0123456789abcdefABCDEF" for ch in drone_id)
        ):
            raise ValueError("drone_id는 32자리 16진수 문자열이어야 합니다.")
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
        """기존 클래스 호출에서 제공하던 이미지 경로와 graph_data를 유지한다."""
        graph = dashboard_dao.get_graph(conn, drone_id, now=now)
        if graph is None:
            return None
        screen = self.get_drone(conn, drone_id)
        if screen is None:
            return None
        return {
            **graph,
            "result_url": screen["result_url"],
            "graph_data": {"time": graph["times"], "series": graph["series"]},
        }


def get_dashboard(conn, drone_id):
    """서비스 응답용 area와 기존 DAO 호출용 areas를 함께 제공한다."""
    row = dashboard_dao.get_dashboard(conn, drone_id)
    if row is None:
        return None
    return {**row, "areas": row["area"]}


def change_areas(conn, drone_id, area_id):
    """배치 변경 후 DroneSummary 반환. 커밋은 서비스에서 수행한다."""
    dao = DroneDAO()
    if dao.update_demo_zone(conn, drone_id, area_id) is None:
        return None
    return drone_summary(dao.get_drone(conn, drone_id))


# 기존 서비스의 drone_dao 호출 경로를 유지하고 대시보드 로직은 한 곳에서 관리한다.
get_graph = dashboard_dao.get_graph
get_usage_counts = dashboard_dao.get_usage_counts
get_active_count = dashboard_dao.get_active_count
get_dashboard_model = dashboard_dao.get_dashboard_model
get_graph_model = dashboard_dao.get_graph_model
get_usage_model = dashboard_dao.get_usage_model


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
        if type(area_id) is not int or not 0 <= area_id <= 999:
            raise ValueError("작전지 번호는 0~999")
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
    if type(zone_id) is not int or not 0 <= zone_id <= 999:
        raise ValueError("작전지 번호는 0~999입니다.")
    return zone_id


def update_demo_zones(conn, zone_id, name=None, media_id=None, *, area_info=None):
    return AreaDAO().update(
        conn, _zone_number(zone_id), name, media_id, area_info=area_info
    )


def delete_demo_zones(conn, zone_id):
    return AreaDAO().delete_by_id(conn, _zone_number(zone_id))
