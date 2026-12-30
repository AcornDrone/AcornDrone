# 공통 의존성: 로그인 및 역할(RBAC) 확인
from typing import Annotated

from fastapi import Depends, HTTPException, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from service import auth_service

bearer = HTTPBearer(auto_error=False)
_ADMIN_ROLES = frozenset({"ADMIN", "SUPER", "SUPER_ADMIN"})
_SUPER_ADMIN_ROLES = frozenset({"SUPER", "SUPER_ADMIN"})


def get_current_claims(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)],
) -> dict:
    """토큰을 확인하고 활성 세션 클레임을 돌려준다. 실패하면 401."""
    claims = auth_service._active_claims(credentials.credentials) if credentials else None
    if claims is None:
        raise HTTPException(
            status_code=401,
            detail="로그인이 필요하거나 세션이 유효하지 않습니다.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return claims


def get_current_member_no(
    claims: Annotated[dict, Depends(get_current_claims)],
) -> str:
    """로그인한 사람의 군번(member_no)을 돌려준다."""
    return claims["sub"]


def require_admin(
    claims: Annotated[dict, Depends(get_current_claims)],
) -> str:
    """관리자 또는 최고관리자 권한 확인. 실패하면 403."""
    if str(claims.get("role", "")).upper() not in _ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="관리자 권한이 필요합니다.")
    return claims["sub"]


def require_super_admin(
    claims: Annotated[dict, Depends(get_current_claims)],
) -> str:
    """최고관리자 권한 확인. 실패하면 403."""
    if str(claims.get("role", "")).upper() not in _SUPER_ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="최고관리자 권한이 필요합니다.")
    return claims["sub"]


# 라우터 전체에 로그인을 걸 때 쓰는 이름 (dependencies=[Depends(require_login)])
require_login = get_current_member_no

# 로그인한 사람의 군번이 필요한 API에서 쓰는 타입
CurrentMember = Annotated[str, Depends(get_current_member_no)]