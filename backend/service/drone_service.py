from cctv_service import DroneSummary
from cctv_service import get_areas




def change_areas(area_id):
    area = get_areas(area_id)
    return DroneSummary(
        drone_id=None,
        drone_name=None,
        status=None,
        area=area
    )

