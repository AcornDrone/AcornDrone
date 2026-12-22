# 공통 의존성: 로그인 확인
from typing import Annotated

from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from service import auth_service

bearer = HTTPBearer(auto_error=False)


def get_current_member_no(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)],
) -> str:
    """토큰을 확인하고 로그인한 사람의 군번(member_no)을 돌려준다. 실패하면 401"""
    claims = auth_service._active_claims(credentials.credentials) if credentials else None
    if claims is None:
        raise HTTPException(
            status_code=401,
            detail="로그인이 필요하거나 세션이 유효하지 않습니다.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return claims["sub"]


# 라우터 전체에 로그인을 걸 때 쓰는 이름 (dependencies=[Depends(require_login)])
require_login = get_current_member_no

# 로그인한 사람의 군번이 필요한 API에서 쓰는 타입
CurrentMember = Annotated[str, Depends(get_current_member_no)]

# TODO: 관리자 권한(grade) 확인은 서비스 담당이 등급 조회 함수를 만들면 추가