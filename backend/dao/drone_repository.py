"""API 명세서의 모듈명 지원."""

from .drone_dao import DroneDAO as DroneRepository  # (가칭)

update_demo_zone = DroneRepository().update_demo_zone
insert = DroneRepository().insert
delete_by_id = DroneRepository().delete_by_id
