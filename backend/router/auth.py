# 인증 컨트롤러
# 초기 로그인 및 회원가입

from fastapi import APIRouter, Body, HTTPException, Path, Query, Response

import logging

from schema.auth_schemas import LoginRequest, LoginResponse, LogoutRequest, LogoutResponse, RegisterRequest, RegisterResponse
from service import auth_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", operation_id="API-01", summary="login", response_model=LoginResponse,
             openapi_extra={"login_ids": ["user_login_01","user_login_05"]})
def login(data: LoginRequest):
    return auth_service.login(data)


@router.post("/logout", operation_id="API-02", summary="logout", response_model=LogoutResponse,
             openapi_extra={"login_ids": "user_login_03"})
def logout(data: LogoutRequest):
    return auth_service.logout(data)

# 관리자 승인이 필요해서 return 데이터 구조를 바꿔야하지 않을까?
@router.post("/register", operation_id="API-03", summary="register", response_model=RegisterResponse,
             openapi_extra={"login_ids": "user_regist_01"})
def register(data: RegisterRequest):
    # 회원가입 로직을 여기에 구현합니다.
    # 예: 데이터베이스에 사용자 정보를 저장하고, 성공 여부를 반환합니다.
    # 아래는 예시로 성공적인 회원가입을 가정한 응답입니다.
    return RegisterResponse(success=True, message="회원가입이 완료되었습니다.")