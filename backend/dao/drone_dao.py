"""API-08. 드론의 작전지 변경"""
from . import one, execute


class DroneDAO:
    @staticmethod
    def select_area(conn, area_id):
        """변경할 작전지와 그곳에 배치된 드론 조회"""
        sql = """
            SELECT a.area_id, c.area_name, a.drone_id
            FROM area a
            JOIN area_code c
            ON c.area_id = a.area_id
            WHERE a.area_id = :area_id AND a.del_yn = 'N'
        """
        return one(conn, sql, area_id=area_id)
    
    def update_area(conn, drone_id, area_id):
        """새 작전지에 드론 넣기"""
        sql = """
            UPDATE area
            SET drone_id = HAXTORAW(:drone_id)
            WHERE area_id = :area_id
              AND drone_id IS NULL
              AND del_yn = 'N'
            """
            
        return execute(conn, sql, drone_id=drone_id, area_id=area_id)
    
    def clear_area(conn, drone_id):
        """작전지 비우기"""
        sql = """
            UPDATE area
            SET drone_id = NULL
            WHERE drone_id = HAXTORAW(:drone_id)
        """
        
        return execute(conn, sql, drone_id=drone_id)