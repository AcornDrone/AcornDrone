from fastapi import HTTPException # ?


from schema.cctv_schemas import *



def get_cctvs():
    drones = list(get_drones())
    return CCTVResponse(drones=drones)

def get_drones():
    areas = get_areas()
    return DroneSummary(
        drone_id=None,
        drone_name=None,
        status=None,
        area=areas
    )

def get_areas(area_id):
    items = list(get_area_images())
    
    return AreaSummary(
        area_id=area_id,
        area_name=None,
        img_count=None,
        items=items,
        next_after=None
    )

# seq는 확인필요
def get_area_images():
    return CCTVImage(
        seq=None,
        orig_id=None,
        original_url=None,
        restored_url=None,
        detected_url=None
    )