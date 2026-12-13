from schema.drone_schemas import Drone
from schema.dashboard_schemas import DashboardResponse, GraphResponse, UsageResponse

# test_image_schemas를 사용해야함

def get_dashboard(drone_id: str) -> DashboardResponse:
    # 여기서 실제로 드론 정보를 가져오는 로직을 구현해야 합니다.
    # 예를 들어, 데이터베이스에서 드론 정보를 조회하거나, 외부 API를 호출할 수 있습니다.
    # 현재는 테스트용으로 하드코딩된 데이터를 반환합니다.
    
    if Drone.drone_id == drone_id:
        drone = Drone(drone_id=drone_id)
    
    # 테스트용으로 하드코딩된 URL을 반환합니다.
    # 실제는 ai 모델에서 생성된 영상 URL을 반환해야 합니다.
    video_url = f"https://example.com/videos/{drone_id}.mp4"
    restored_url = f"https://example.com/restored_videos/{drone_id}.mp4"
    result_url = f"https://example.com/results/{drone_id}.mp4"
    
    return DashboardResponse(drone=drone, video_url=video_url, restored_url=restored_url, result_url=result_url)
    # return [DashboardResponse(drone=drone, video_url=video_url, restored_url=restored_url, result_url=result_url),
    #         GraphResponse(drone_id=drone_id, result_url=result_url, graph_data=get_graph(drone_id)["graph_data"]),
    #         get_active_count()]

def get_drone_status(drone_id: str) -> Drone:
    # 여기서 실제로 드론 상태 정보를 가져오는 로직을 구현해야 합니다.
    # 예를 들어, 데이터베이스에서 드론 상태 정보를 조회하거나, 외부 API를 호출할 수 있습니다.
    # 현재는 테스트용으로 하드코딩된 데이터를 반환합니다.
    
    if Drone.drone_id == drone_id:
        drone = Drone(drone_id=drone_id)
    
    # 테스트용으로 하드코딩된 드론 상태 정보를 반환합니다.
    return drone

def get_graph(drone_id: str) -> dict:
    # 여기서 실제로 그래프 데이터를 가져오는 로직을 구현해야 합니다.
    # 예를 들어, 데이터베이스에서 그래프 데이터를 조회하거나, 외부 API를 호출할 수 있습니다.
    # 현재는 테스트용으로 하드코딩된 데이터를 반환합니다.
    
    if Drone.drone_id == drone_id:
        drone = Drone(drone_id=drone_id)
    
    # 테스트용으로 하드코딩된 그래프 데이터를 반환합니다.
    graph_data = {
        "time": ["2024-01-01 00:00", "2024-01-01 01:00", "2024-01-01 02:00"],
        
    }
    
    return {
        "drone_id": drone_id,
        "result_url": f"https://example.com/results/{drone_id}.mp4",
        "graph_data": graph_data
    }
    
def get_active_count() -> UsageResponse:
    # 여기서 실제로 활성화된 드론의 수를 가져오는 로직을 구현해야 합니다.
    # 예를 들어, 데이터베이스에서 활성화된 드론의 수를 조회하거나, 외부 API를 호출할 수 있습니다.
    # 현재는 테스트용으로 하드코딩된 데이터를 반환합니다.
    
    # Drone db에서 status가 "운용 중"/"대기 중"인 드론의 수를 각각 active_count/idle_count로 가져와서 반환해야 합니다.
    active_count = 5  # 테스트용으로 하드코딩된 활성화된 드론의 수
    idle_count = 3   # 테스트용으로 하드코딩된 비활성화된 드론의 수
    
    return UsageResponse(active=active_count, idle=idle_count)