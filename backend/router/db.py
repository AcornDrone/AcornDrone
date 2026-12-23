# 데이터베이스 컨트롤러
# 필요 시 분리

from fastapi import APIRouter


router = APIRouter(prefix="/api/db", tags=["db"])
