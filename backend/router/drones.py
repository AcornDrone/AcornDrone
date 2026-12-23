from fastapi import APIRouter
from fastapi import status

from schema.cctv_schemas import DroneSummary

router = APIRouter(prefix="/api/drones", tags=["drones"])




@router.patch("/{drone_id}", operation_id="API-08", summary="작전지 위치 변경",
              status_code=status.HTTP_200_OK, response_model=DroneSummary,
              openapi_extra={""})