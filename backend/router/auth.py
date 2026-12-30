
from pathlib import Path

from fastapi import APIRouter, Request

from fastapi import Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.templating import Jinja2Templates

from schema.auth_schemas import LoginRequest, LoginResponse, LogoutResponse, RegistRequest, RegistResponse, AuthErrorResponse
from service import auth_service

from typing import Annotated
import logging
"""Auth Router
로그인, 로그아웃, 회원가입
decorator.method: path, operation_id, summary, status_code, response_model, responses, operation_extra)
"""


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth", tags=["auth"])
bearer = HTTPBearer(auto_error=False)

# 화면(html)용 라우터: 데이터 API와 달리 주소 앞에 /api가 붙지 않는다
page_router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory=Path(__file__).resolve().parents[2] / "frontend")


# 로그인, 회원가입 화면(html). 주소창으로 열 때는 토큰이 없으므로 로그인 확인을 걸지 않는다
@page_router.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html")


@router.post("/login", operation_id="API-01", summary="로그인", 
             status_code=status.HTTP_200_OK, response_model=LoginResponse,
             responses= {
                 401: {"model": AuthErrorResponse, "description": "로그인 정보 불일치"},
                 403: {"model": AuthErrorResponse, "description": "관리자 승인 대기"},
                 423: {"model": AuthErrorResponse, "description": "일시 잠금"},
                 503: {"model": AuthErrorResponse, "description": "서비스 미연결"}
             },
             openapi_extra={"x-requirement_ids": ["user_login_01","user_login_05"]})
def login(data: LoginRequest):
    return auth_service.login(data)

    

@router.post("/logout", operation_id="API-02", summary="로그아웃", 
             status_code=status.HTTP_200_OK, response_model=LogoutResponse,
             responses={401: {"model": AuthErrorResponse, "description": "토큰 누락, 만료 또는 인증 실패"}},
             openapi_extra={"x-requirement_ids": "user_login_03"})
def logout(credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)]):
    return auth_service.logout(credentials)



@router.post("/regist", operation_id="API-03", summary="회원가입", 
             status_code=status.HTTP_200_OK, response_model=RegistResponse,
             responses={409: {"model": AuthErrorResponse, "description": "이미 가입된 군번" }},
             openapi_extra={"x-requirement_ids": "user_regist_01"})
def register(data: RegistRequest):
    return auth_service.register(data)



"""status
200	HTTP_200_OK	요청 성공
201	HTTP_201_CREATED	리소스 생성 성공
400	HTTP_400_BAD_REQUEST	잘못된 요청
401	HTTP_401_UNAUTHORIZED	인증 실패
403	HTTP_403_FORBIDDEN	접근 거부
409	HTTP_409_CONFLICT	데이터 충돌
422	HTTP_422_UNPROCESSABLE_ENTITY	입력 검증 실패
423	HTTP_423_LOCKED	잠금
503	HTTP_503_SERVICE_UNAVAILABLE	서비스 이용 불가
"""