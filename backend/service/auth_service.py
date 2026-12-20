# service
import os
import jwt
from secrets import token_bytes, token_urlsafe
from threading import Lock

from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials

from core.security import hash_password, verify_password

from schema.auth_schemas import LoginRequest, LoginResponse, LogoutResponse, RegistRequest, RegistResponse, AuthErrorResponse


import oracledb

from core.database import DBConnection
from core.config import settings
from dao.auth_dao import AuthDAO



#=============================================
# test data
ATTEMPTS = 5
_SIGNING_KEY = token_bytes(32)
_lock = Lock()
auth_dao = AuthDAO()
# login_lock = Lock()

# users = {}
_sessions: dict[str, str] = {}
# def _new_user(
#     password: str,
#     approved: bool = False,
#     locked: bool = False
# ) -> dict:

#     return {
#         "password": hash_password(password),
#         "is_approved": approved,
#         "is_locked": locked,
#         "failed_attempts": 0,
#     }

# users["user01"] = _new_user("1234",approved=True)

# users["user02"] = _new_user("1234")

# users["user03"] = _new_user("1234",approved=True,locked=True)
#=============================================



def login(data:LoginRequest) ->LoginResponse | JSONResponse:
    
    print("login ing...")
    try:
        # 1. DB 연결
        with DBConnection.get_connection() as conn:
            

            user = auth_dao.do_select_one(data.user_id, conn)

            if user is None or user["death_dt"] is not None:
                return error_response(401,"로그인 정보가 일치하지 않습니다.")

            if user["account_lock"] == "Y":
                return error_response(423,"계정이 잠겨 있습니다.")
            
            password = data.password.get_secret_value()
            password_valid = verify_password(password, user["password"])
            
            if not password_valid:
                count = user["login_fail_cnt"] + 1
                locked = count >= settings.LOGIN_MAX_FAIL
                
                auth_dao.do_update(data.user_id, count, "Y" if locked else "N", conn)
                
                conn.commit()
                
                if locked:
                    with _lock:
                        for key, owner in list(_sessions.items()):
                            if owner == data.user_id:
                                del _sessions[key]
                    
                    return error_response(423,"5회 초과로 계정이 잠겼습니다..")

                return error_response(401,"로그인 정보가 일치하지 않습니다.")
            
            if user["approve_account"] !="Y":
                return error_response(403,"관리자 승인 대기중.")
            
            auth_dao.do_update(data.user_id, 0, "N", conn)
            conn.commit()
            
            with _lock:
                token = _issue_token(data.user_id)

            # 12. 로그인 성공 응답
            return LoginResponse(
                message="로그인 성공",
                access_token=token
                )

    except oracledb.Error:
        return error_response(
            503,
            "DB 처리에 실패했습니다."
        )

    except jwt.PyJWTError:
        return error_response(
            503,
            "인증 토큰 발급 실패."
        )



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


# def register(data: RegistRequest) -> RegistResponse:
#     with _lock:
            
#         if data.user_id in users:
#             return error_response(409, "이미 존재하는 사용자입니다.")
        
#         password = data.password.get_secret_value()
        
#         users[data.user_id] = _new_user(password, approved=False, locked=False)
        
#         return RegistResponse(success=True, message="회원가입이 완료되었습니다. 관리자 승인 후 이용가능합니다.")


def error_response(code:int, message: str)->JSONResponse:
    body = AuthErrorResponse(message=message)
    headers = ({"WWW-Authenticate": "Bearer"} if code == 401 else {})
    return JSONResponse(status_code=code, content=body.model_dump(), headers=headers)

