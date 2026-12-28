"""CCTV 화면과 대시보드에서 공통으로 사용하는 기체·이미지 조회."""

from . import query


# 삭제되지 않은 작전지가 여럿이어도 기체마다 한 행만 반환한다.
DRONE_FROM = """
    FROM drone d
    LEFT JOIN (
        SELECT drone_id, MIN(area_id) AS area_id
        FROM area
        WHERE del_yn = 'N' AND drone_id IS NOT NULL
        GROUP BY drone_id
    ) a ON a.drone_id = d.drone_id
    LEFT JOIN area_code c ON c.area_id = a.area_id
"""

DRONE_SELECT = """
    SELECT d.drone_id, d.drone_name, d.status, a.area_id, c.area_name
""" + DRONE_FROM + " WHERE d.del_yn = 'N'"


class CCTVDAO:
    @staticmethod
    def select_images(conn, area_id, *, after=0, limit=2):
        """기본은 최신 두 장. 다음 페이지는 직전 응답의 next_after부터 이어진다."""
        if type(after) is not int or after < 0 or type(limit) is not int or not 1 <= limit <= 50:
            raise ValueError("after는 0 이상, limit은 1~50 사이의 정수여야 합니다.")
        if area_id is None:
            return []
        sql = """
            SELECT *
            FROM (
                SELECT ROW_NUMBER() OVER (ORDER BY i.cap_dt DESC, i.orig_id DESC) AS seq,
                       i.orig_id, i.orig_path AS original_url, i.clean_path AS restored_url,
                       i.det_path AS detected_url, i.cap_dt, COUNT(*) OVER () AS img_count
                FROM image i
                JOIN area a ON i.area_id = a.area_id AND a.del_yn = 'N'
                WHERE i.area_id = :area_id
            )
            WHERE seq > :after_seq AND seq <= :last_seq
            ORDER BY seq
        """
        return query(conn, sql, {"area_id": area_id, "after_seq": after, "last_seq": after + limit})

    @staticmethod
    def select_drones(conn):
        """CCTV 화면용 기체를 이름과 ID 순서로 최대 네 대 조회한다."""
        sql = DRONE_SELECT + " ORDER BY d.drone_name, d.drone_id FETCH FIRST 4 ROWS ONLY"
        return query(conn, sql)
