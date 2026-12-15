from fastapi import APIRouter

from schema.cctv_schemas import CCTVResponse, DetailsResponse

from service import cctv_service

router = APIRouter(prefix="/api/drones", tags=["cctv"])




