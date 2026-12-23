from service.cctv_service import get_areas
from schema.dashboard_schemas import *

def get_dashboard() -> DashboardResponse:
    
    areas = get_areas()
    
    return DashboardResponse(
        drone_id=None,
        drone_name=None,
        status=None,
        areas=areas,
        capture_time=None
    )


def get_graph() -> GraphResponse:
    series = list(get_series())
    return GraphResponse(drone_id=None, times=None, series=series)

def get_series()->GraphSeries:
    counts=None
    return GraphSeries(label=None, counts=counts)


def get_active_count() -> UsageResponse:
    
    return UsageResponse(active=None, idle=None)