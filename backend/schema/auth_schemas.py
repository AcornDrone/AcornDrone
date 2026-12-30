from pydantic import BaseModel, Field, SecretStr, PastDate
from typing import Literal
from datetime import date
# from core.enums import AccountStatus
"""
API-01 로그인
- 군번, 비밀번호 입력
- 로그인 성공 시 JWT 발급
- 로그인 실패 시 오류 메시지 반환

API-02 로그아웃
- Authorization Header로 JWT 전달
- Request Body 불필요

API-03 회원가입
- 군번, 비밀번호 입력
- 가입 성공 시 관리자 승인대기

To do
- 계정 상태값 정의
- core.enums 사용 여부 결정
- 공통 오류 응답 정의
- 군번 및 비밀번호 정책 확정
"""

#=============================
# 1. 로그인
#=============================

# 로그인
class LoginRequest(BaseModel):
    member_no: str = Field(min_length=1, max_length=11, pattern=r"\S", description="군번")
    password: SecretStr = Field(min_length=1, max_length=100, description="비밀번호")

# 로그인 성공
class LoginResponse(BaseModel):
    success: Literal[True] = True
    message: str
    access_token: str = Field(min_length=1, pattern=r"\S", description="access_token")
    token_type: Literal["bearer"] = "bearer"
    role: Literal["user", "admin", "super_admin"]  

#=============================
# 2. 로그아웃
#=============================
# 로그아웃
class LogoutResponse(BaseModel):
    success: bool
    message: str


#=============================
# 3. 회원가입
#=============================

# 회원가입

class RegistRequest(BaseModel):
    member_no: str = Field(min_length=1, max_length=11, pattern=r"^[A-Za-z0-9-]+$", description="군번")
    password: SecretStr = Field(min_length=1, max_length=100, description="비밀번호")
    name: str = Field(min_length=1, max_length=20, pattern=r"\S", description="이름")
    unit_name: str = Field(min_length=1, max_length=8, pattern=r"\S", description="부대명")
    rank: str = Field(min_length=1, max_length=10, pattern=r"\S", description="계급")
    gender: Literal["M","F"]= Field(description="성별")
    birth_dt: PastDate = Field(description="생년월일")
    
    
# 회원가입 성공(승인대기)
class RegistResponse(BaseModel):
    success: bool
    message: str
    account_status: Literal["승인대기"] = "승인대기"
    # account_status: Literal[AccountStatus.PENDING] = AccountStatus.PENDING


#=============================
# 4. 인증에러
#=============================

# 로그인, 로그아웃, 회원가입 실패에 대한
class AuthErrorResponse(BaseModel):
    detail: str


if __name__ == "__main__":
    data = LoginRequest(user_id="user01", password="1234")
    print(data)