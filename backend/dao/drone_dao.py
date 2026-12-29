"""기체 관리 및 작전지 배치. 트랜잭션은 호출자가 관리한다."""

from uuid import uuid4

from schema.cctv_schemas import AreaSummary, DroneSummary

from . import execute, has_column, one, query, require
from .cctv_dao import CCTVDAO, DRONE_FROM
from .dashboard_dao import DashboardDAO


class DroneDAO:
    @staticmethod
    def _sql(conn):
        battery = "d.battery" if has_column(conn, "drone", "battery") else "NULL"
        altitude = "d.altitude" if has_column(conn, "drone", "altitude") else "NULL"
        return f"""
            SELECT d.drone_id, d.drone_name, c.area_name AS sector, a.area_id,
                   s.status_name AS status, {battery} AS battery, {altitude} AS altitude
            {DRONE_FROM}
            JOIN drone_status_code s ON d.status = s.status
            WHERE d.del_yn = 'N'
        """

    def get_all(self, conn):
        return query(conn, self._sql(conn) + " ORDER BY d.drone_id")

    def get_drone_status(self, conn, drone_id):
        return one(conn, self._sql(conn) + " AND d.drone_id=:did", did=drone_id)

    do_select_one = get_drone_status

    def get_active_count(self, conn):
        return DashboardDAO.select_usage(conn)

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
            conn,
            "UPDATE drone SET del_yn='Y' WHERE drone_id=:did",
            did=drone_id,
        )

    do_save, do_delete = insert, delete_by_id

    def get_drone(self, conn, drone_id):
        """API-08용 현재 배치와 CCTV 첫 페이지를 조회한다."""

        row = DashboardDAO.select_main_drone(conn, drone_id)

        if row is None:
            return None

        area_id = row.pop("area_id")
        area_name = row.pop("area_name")
        row["area"] = None

        if area_id is not None:
            images = CCTVDAO.select_images(conn, area_id)
            count = images[0]["img_count"] if images else 0

            keys = (
                "seq",
                "orig_id",
                "original_url",
                "restored_url",
                "detected_url",
            )

            row["area"] = {
                "area_id": area_id,
                "area_name": area_name,
                "img_count": count,
                "items": [{k: image[k] for k in keys} for image in images],
                "next_after": (
                    images[-1]["seq"]
                    if images and images[-1]["seq"] < count
                    else None
                ),
            }

        return row

    # API-08. 드론의 작전지 변경
    @staticmethod
    def select_area(conn, area_id):
        """변경할 작전지와 그곳에 배치된 드론 조회"""

        sql = """
            SELECT a.area_id, c.area_name, a.drone_id
            FROM area a
            JOIN area_code c
            ON c.area_id = a.area_id
            WHERE a.area_id = :area_id
              AND a.del_yn = 'N'
        """

        return one(conn, sql, area_id=area_id)

    @staticmethod
    def update_area(conn, drone_id, area_id):
        """새 작전지에 드론 넣기"""

        sql = """
            UPDATE area
            SET drone_id = :drone_id
            WHERE area_id = :area_id
              AND drone_id IS NULL
              AND del_yn = 'N'
        """

        return execute(conn, sql, drone_id=drone_id, area_id=area_id)

    @staticmethod
    def clear_area(conn, drone_id):
        """작전지 비우기"""

        sql = """
            UPDATE area
            SET drone_id = NULL
            WHERE drone_id = :drone_id
        """

        return execute(conn, sql, drone_id=drone_id)


def change_areas(conn, drone_id, area_id):
    """배치 변경 후 현재 기체 정보를 반환한다. 커밋은 서비스에서 수행한다."""

    dao = DroneDAO()

    if dao.update_demo_zone(conn, drone_id, area_id) is None:
        return None

    return dao.get_drone(conn, drone_id)


def change_areas_model(conn, drone_id: str, request) -> DroneSummary | None:
    """기존 정수, 사전 및 요청 모델 호출을 지원한다."""

    from typing import Annotated
    from pydantic import TypeAdapter

    did = TypeAdapter(Annotated[str, *DroneSummary.model_fields["drone_id"].metadata])
    aid = TypeAdapter(Annotated[int, *AreaSummary.model_fields["area_id"].metadata])

    did.validate_python(drone_id)

    if isinstance(request, dict):
        request = request.get("area_id")

    area_id = aid.validate_python(
        getattr(request, "area_id", request),
        strict=True,
    )

    row = change_areas(conn, drone_id, area_id)

    return None if row is None else DroneSummary.model_validate(row)


class AreaDAO:
    def _sql(self, conn):
        media = "a.media_id" if has_column(conn, "area", "media_id") else "NULL"

        return f"""
            SELECT a.area_id,
                   a.area_id AS zone_id,
                   c.area_name,
                   c.area_name AS name,
                   a.area_info,
                   {media} AS media_id
            FROM area a
            JOIN area_code c ON a.area_id=c.area_id
            WHERE a.del_yn='N'
        """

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
            area_id = one(
                conn,
                "SELECT area_code_seq.NEXTVAL AS num FROM dual",
            )["num"]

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
        conn,
        _zone_number(zone_id),
        name,
        media_id,
        area_info=area_info,
    )


def delete_demo_zones(conn, zone_id):
    return AreaDAO().delete_by_id(conn, _zone_number(zone_id))