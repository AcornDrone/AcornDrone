from fastapi import HTTPException # ?

from schema.drone_schemas import Drone
from schema.cctv_schemas import CCTVResponse, DetailsResponse



DRONES = {
    "DRONE-01": CCTVResponse(
        drone=Drone(
            drone_id="DRONE-01",
            sector="A-01 구역",
            status="운용 중",
            battery=86,
            altitude=110,
            is_active=True
        ),
        video_url=None
    ),

    "DRONE-02": CCTVResponse(
        drone=Drone(
            drone_id="DRONE-02",
            sector="B-04 구역",
            status="운용 중",
            battery=78,
            altitude=120,
            is_active=True
        ),
        video_url=None
    ),

    "DRONE-03": CCTVResponse(
        drone=Drone(
            drone_id="DRONE-03",
            sector="C-02 구역",
            status="대기 중",
            battery=94,
            altitude=0,
            is_active=False
        ),
        video_url=None
    )
}

def get_drones():
    return list(DRONES.values())

def get_drone(drone_id: str):
    return DRONES.get(drone_id)

def get_details(drone_id: str):
    drone = get_drone(drone_id)
    if not drone:
        raise HTTPException(status_code=404, detail="Drone not found")
    return DetailsResponse(video_url=drone.video_url)