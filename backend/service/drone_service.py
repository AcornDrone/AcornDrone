from cctv_service import DroneSummary
from cctv_service import get_areas
from schema.drone_schemas import ChangeAreaRequest



def change_areas(drone_id, request: ChangeAreaRequest):
    area = get_areas(request.area_id)
    return DroneSummary(
        drone_id=drone_id,
        drone_name=None,
        status=None,
        area=area
    )

