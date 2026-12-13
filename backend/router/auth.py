# 인증 컨트롤러
# 초기 로그인 및 회원가입

from fastapi import APIRouter, Body, HTTPException, Path, Query, Response

import logging

from schema.auth_schemas import LoginRequest, LoginResponse
from service import auth_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", operation_id="API-01", summary="login", response_model=LoginResponse,
             openapi_extra={"login_ids": ["user_login_01","user_login_05"]})
def login(data: LoginRequest):
    return auth_service.login(data)




