from fastapi import APIRouter

from schema.cctv_schemas import CCTVResponse, DetailsResponse

from service import cctv_service

router = APIRouter(prefix="/api/cctv", tags=["cctv"])


# CCTV 화면 목록 조회
@router.get("", operation_id="API-07", summary="CCTV 화면 목록 조회", response_model=list[CCTVResponse],
            openapi_extra={"cctv_ids": ["user_cctv_01", "user_move_01"]})
def get_cctvs():
    """
    CCTV 화면 목록 조회
    """
    return cctv_service.get_cctvs()


