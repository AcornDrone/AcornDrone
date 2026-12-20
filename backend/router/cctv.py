from fastapi import APIRouter

from schema.cctv_schemas import CCTVResponse, DetailsResponse

from service import cctv_service

router = APIRouter(prefix="/api/cctv", tags=["cctv"])



@router.get("/slots",summary="CCTV 전체 화면 조회", response_model=CCTVResponse,)
def get_cctv_slots():
    return cctv_service.get_cctv_slots()






# 드론 화면 조회
@router.get("", operation_id="API-10", summary="CCTV 화면 목록", response_model=list[CCTVResponse],
            openapi_extra={"cctv_ids": ["user_cctv_01", "user_move_01"]})
def get_drones():
    """
    CCTV 화면 목록 조회
    """
    return cctv_service.get_drones()

# 드론 선택
@router.get("/{drone_id}", operation_id="API-11", summary="선택 기체 조회", response_model=CCTVResponse,
            responses={404: {"description": "Drone not found"}},
            openapi_extra={"cctv_ids": ["user_cctv_02"]})
def get_drone(drone_id: str):
    """
    선택 기체 조회
    """
    
    return cctv_service.get_drone(drone_id)

# 드론 상세 화면
@router.get("/{drone_id}/details", operation_id="API-12", summary="원본과 현재 화면 비교", response_model=DetailsResponse,
            responses={404: {"description": "Drone not found"}},
            openapi_extra={"cctv_ids": ["user_cctv_03"]})
def get_details(drone_id: str):
    """
    원본과 현재 화면 비교
    """
    return cctv_service.get_details(drone_id)



'''
API-10	CCTV	"user_cctv_01
user_move_01"	"CCTV 화면 목록
CCTV와 명령 화면 공유. 화면이 없으면 No Signal 표시"

API-11	CCTV	user_cctv_02	"선택 기체 조회
선택한 기체 ID는 브라우저에서 유지"

API-12	CCTV	user_cctv_03	"원본과 현재 화면 비교
녹화본 비교용. 팝업 또는 전체 화면 추가 필요"
'''
