from core.database import DBConnection
from dao.drone_dao import DroneDAO

with DBConnection.get_connection() as conn:
    for area_id in (1, 5, 99):
        print(DroneDAO.select_area(conn, area_id))