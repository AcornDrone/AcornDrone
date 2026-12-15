# service
import os
import jwt
from secrets import token_bytes, token_urlsafe
from threading import Lock

from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials

from core.security import hash_password, verify_password

from schema.auth_schemas import LoginRequest, LoginResponse, LogoutResponse, RegistRequest, RegistResponse, AuthErrorResponse


#=============================================
# test data
ATTEMPTS = 5
_SIGNING_KEY = token_bytes(32)
_lock = Lock()

# login_lock = Lock()

users = {}
_sessions: dict[str, str] = {}
def _new_user(
    password: str,
    approved: bool = False,
    locked: bool = False
) -> dict:

    return {
        "password": hash_password(password),
        "is_approved": approved,
        "is_locked": locked,
        "failed_attempts": 0,
    }

users["user01"] = _new_user("1234",approved=True)

users["user02"] = _new_user("1234")

users["user03"] = _new_user("1234",approved=True,locked=True)
#=============================================



def login(data:LoginRequest) ->LoginResponse | JSONResponse:
    
    print("login ing...")
    with _lock:
        user = users.get(data.user_id)
        if user is None:
            return error_response(401,"로그인 정보가 일치하지 않습니다.")

        if user["is_locked"]:
            return error_response(423,"계정이 잠겨 있습니다.")

        password = data.password.get_secret_value()
        password_valid = verify_password(password, user["password"])
        
        if not password_valid:
            user["failed_attempts"] +=1

            if user["failed_attempts"] >= ATTEMPTS:
                user["is_locked"] = True
                
                for jti, owner in list(_sessions.items()):
                    if owner == data.user_id:
                        del _sessions[jti]
                
                return error_response(423,"5회 초과로 계정이 잠겼습니다..")

            return error_response(401,"로그인 정보가 일치하지 않습니다.")
        
        user["failed_attempts"] = 0
        
        if not user["is_approved"]:
            return error_response(403,"관리자 승인 대기중.")

        try:
            token = _issue_token(data.user_id)
            
        except jwt.PyJWTError:
            return error_response(503,"인증 토큰 발급 실패.")
                    
        return LoginResponse(message="로그인 성공", access_token=token)

def _issue_token(user_id: str) -> str:
    jti = token_urlsafe(24)
    payload = {"sub": user_id, "jti": jti}
    token = jwt.encode(payload, _SIGNING_KEY, algorithm="HS256")
    _sessions[jti] = user_id
    return token
    


def logout(credentials: HTTPAuthorizationCredentials | None) -> LogoutResponse | JSONResponse:
    
    if credentials is None:
        return error_response(401, "인증 토큰이 필요합니다.")
    
    if credentials.scheme.lower() !="bearer":
        return error_response(401, "Bearer 토큰이 필요합니다.")
    
    with _lock:
        claims = _active_claims(credentials.credentials)
        
        if claims is None:
            return error_response(401, "유효하지 않은 토큰입니다.")

        del _sessions[claims["jti"]]
        
        return LogoutResponse(success=True, message="로그아웃 성공")

def _active_claims(token: str) -> dict | None:
    try:
        claims = jwt.decode(token, _SIGNING_KEY, algorithms=["HS256"], options={"require": ["sub", "jti"]})
    except jwt.InvalidTokenError:
        return None
    
    if _sessions.get(claims["jti"]) != claims["sub"]:
        return None
    
    return claims


def register(data: RegistRequest) -> RegistResponse:
    with _lock:
            
        if data.user_id in users:
            return error_response(409, "이미 존재하는 사용자입니다.")
        
        password = data.password.get_secret_value()
        
        users[data.user_id] = _new_user(password, approved=False, locked=False)
        
        return RegistResponse(success=True, message="회원가입이 완료되었습니다. 관리자 승인 후 이용가능합니다.")


def error_response(code:int, message: str)->JSONResponse:
    body = AuthErrorResponse(message=message)
    headers = ({"WWW-Authenticate": "Bearer"} if code == 401 else {})
    return JSONResponse(status_code=code, content=body.model_dump(), headers=headers)

