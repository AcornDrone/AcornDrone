"""API-30~33. area_code는 이름, area는 배치 상태를 보관한다."""

from ._db import execute, has_column, one, query, require


class ZoneRepository:  # (가칭)
    def _sql(self, conn):
        media = "a.media_id" if has_column(conn, "area", "media_id") else "NULL"
        return f"""SELECT a.area_id AS zone_id,c.area_name AS name,{media} AS media_id
            FROM area a JOIN area_code c ON a.area_id=c.area_id WHERE a.del_yn='N'"""

    def find_all(self, conn):
        return query(conn, self._sql(conn) + " ORDER BY a.area_id")

    def _get(self, conn, zone_id):
        return one(conn, self._sql(conn) + " AND a.area_id=:z", z=zone_id)

    def insert(self, conn, name, media_id):
        require(conn, "area", "media_id")
        if not name or media_id is None:
            raise ValueError("name, media_id 필수")
        z = one(conn, "SELECT area_code_seq.NEXTVAL AS num FROM dual")["num"]
        execute(
            conn, "INSERT INTO area_code(area_id,area_name) VALUES(:z,:n)", z=z, n=name
        )
        execute(
            conn, "INSERT INTO area(area_id,media_id) VALUES(:z,:m)", z=z, m=media_id
        )
        return self._get(conn, z)

    def update(self, conn, zone_id, name=None, media_id=None):
        if name is None and media_id is None:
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
                z=zone_id,
                n=name,
            )
        if media_id is not None:
            execute(
                conn,
                "UPDATE area SET media_id=:m WHERE area_id=:z",
                z=zone_id,
                m=media_id,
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


_repo = ZoneRepository()
find_all = _repo.find_all
insert = _repo.insert
update = _repo.update
delete_by_id = _repo.delete_by_id
