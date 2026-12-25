"""API-04,07,08. 촬영 시각 내림차순으로 첫 두 장과 다음 조회 위치를 제공한다."""
from . import has_column, query


class CCTVDAO:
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