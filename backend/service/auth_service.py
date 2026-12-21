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

from datetime import datetime

#=============================================
# test data
ATTEMPTS = 5
_SIGNING_KEY = token_bytes(32)
_lock = Lock()
auth_dao = AuthDAO()
_sessions: dict[str, str] = {}




def login(data:LoginRequest) ->LoginResponse | JSONResponse:
    
    print("login ing...")
    try:
        # 1. DB 연결
        with DBConnection.get_connection() as conn:
            
            user = auth_dao.do_select_one(data.member_no, conn)

            # user 정보가 없거나 사망한 경우
            if user is None or user["death_dt"] is not None:
                return error_response(401,"로그인 정보가 일치하지 않습니다.")

            # 계정이 잠긴 경우
            if user["account_lock"] == "Y":
                return error_response(423,"계정이 잠겨 있습니다.")
            
            # 입력한 비밀번호와 등록된 비밀번호 대조
            password = data.password.get_secret_value()
            password_valid = verify_password(password, user["password"])
            
            # 비밀번호 틀린 경우
            if not password_valid:
                # 틀린횟수 + 1, 잠금여부 확인
                count = user["login_fail_cnt"] + 1
                locked = count >= settings.LOGIN_MAX_FAIL
                
                # DB에 update
                auth_dao.do_update(data.member_no, count, "Y" if locked else "N", conn)
                
                conn.commit()
                
                if locked:
                    with _lock:
                        for key, owner in list(_sessions.items()):
                            if owner == data.member_no:
                                del _sessions[key]
                    
                    return error_response(423,"5회 초과로 계정이 잠겼습니다..")

                return error_response(401,"로그인 정보가 일치하지 않습니다.")
            
            if user["approve_account"] !="Y":
                return error_response(403,"관리자 승인 대기중.")
            
            auth_dao.do_update(data.member_no, 0, "N", conn) # approve_account를 써야하는데 account_lock을 쓰는중
            conn.commit()
            
            with _lock:
                token = _issue_token(data.member_no)

            # 로그인 성공 응답
            return LoginResponse(message="로그인 성공", access_token=token)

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
    
    if credentials is None or credentials.scheme.lower() !="bearer":
        return error_response(401, "인증 토큰이 필요합니다.")
    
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
    try:
        with DBConnection.get_connection() as conn:
            user = auth_dao.do_select_one(data.member_no, conn)
            if user is not None:
                return error_response(409, "이미 존재하는 사용자입니다.")
            
            new_user = _new_user(data)
            regist = auth_dao.do_save(new_user, conn)
            
            if regist != 1:
                conn.rollback()
                return error_response(503, "회원가입 처리에 실패했습니다.")
            
            conn.commit()
            return RegistResponse(success=True, message="회원가입이 완료되었습니다. 관리자 승인 후 이용가능합니다.")
    except oracledb.IntegrityError as e:
        error, = e.args
        if error.code ==1:
            return error_response(409, "이미 가입된 군번입니다.")
        return error_response(503, "DB 무걸성 오류 발생")
    except oracledb.Error as e:
        return error_response(503,"DB 처리 실패")
    
def _new_user2(data: RegistRequest):
    return {
        "member_no": data.member_no,
        "password": hash_password(data.password.get_secret_value()),
        "name": data.name,
        "rank": data.rank,
        "birth_dt": data.birth_dt,
        "gender": data.gender,
        "unit_name": data.unit_name,
        
        "grade": "USER",
        "approve_account": "N",
        "login_fail_cnt": 0,
        "account_lock": "N",
        "reg_dt": datetime.now(),
        "death_dt": None
    }
    
def _new_user(data: RegistRequest):
    return {
        "member_no": data.member_no,
        "password": hash_password(data.password.get_secret_value()),
        "name": data.name,
        "gender": data.gender,
        "unit_name": data.unit_name,
        "rank": data.rank,
        "birth_dt": data.birth_dt,
        "grade": "USER",
        "reg_dt": datetime.now(),
        "approve_account": "N",
        "login_fail_cnt": 0,
        "account_lock": "N",
        "death_dt": None
    }

def error_response(code:int, message: str)->JSONResponse:
    body = AuthErrorResponse(message=message)
    headers = ({"WWW-Authenticate": "Bearer"} if code == 401 else {})
    return JSONResponse(status_code=code, content=body.model_dump(), headers=headers)

