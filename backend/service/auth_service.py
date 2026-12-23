from datetime import datetime
from secrets import token_urlsafe
from threading import RLock
from time import time

import jwt
import oracledb
from core.config import settings
from core.database import DBConnection
from core.security import hash_password, verify_password
from dao.auth_dao import AuthDAO
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials
from schema.auth_schemas import (
    AuthErrorResponse,
    LoginRequest,
    LoginResponse,
    LogoutResponse,
    RegistRequest,
    RegistResponse,
)

# 최소 키 길이를 검사하는 JWT 서명·검증 객체
_jwt = jwt.PyJWT(options={"enforce_minimum_key_length": True})
# 세션 조회·삭제용 재진입 잠금
_lock = RLock()
# 회원 조회 및 로그인 실패·잠금 상태 갱신
auth_dao = AuthDAO()
# 활성 토큰 ID(jti) → (군번, 만료 시각[Unix 초])
_sessions: dict[str, tuple[str, int]] = {}


def login(data: LoginRequest) -> LoginResponse | JSONResponse:
    try:
        with DBConnection.get_connection() as conn:
            member_no = data.member_no
            # 동시 로그인 처리를 위한 회원 행 잠금
            user = auth_dao.do_select_one(member_no, conn)
            # 미등록·사망 회원에 동일한 오류 응답
            if user is None or user["death_dt"] is not None:
                return error_response(401, "로그인 정보가 일치하지 않습니다.")

            # 비밀번호를 검사하기 전 잠긴 계정 여부 확인
            if user["account_lock"] == "Y":
                return error_response(423, "계정이 잠겨 있습니다.")

            password = data.password.get_secret_value()
            if not verify_password(password, user["password"]):
                # 비밀번호 실패 횟수 기록 및 잠금 기준 확인
                login_fail_cnt = user["login_fail_cnt"] + 1
                account_lock = "Y" if login_fail_cnt >= settings.LOGIN_MAX_FAIL else "N"
                if (
                    auth_dao.do_update(member_no, login_fail_cnt, account_lock, conn)
                    != 1
                ):
                    return error_response(503, "로그인 상태 저장에 실패했습니다.")

                if account_lock == "N":
                    conn.commit()
                    return error_response(401, "로그인 정보가 일치하지 않습니다.")

                # 계정 잠금 저장 후 기존 세션 무효화
                with _lock:
                    conn.commit()
                    for jti, (owner, _) in list(_sessions.items()):
                        if owner == member_no:
                            del _sessions[jti]
                return error_response(423, "계정이 잠겨 있습니다.")

            # 비밀번호 일치 후 관리자 승인 여부 확인
            if user["approve_account"] != "Y":
                return error_response(403, "관리자 승인 대기 중입니다.")

            # 로그인 성공 시 실패 횟수 초기화
            if auth_dao.do_update(member_no, 0, "N", conn) != 1:
                return error_response(503, "로그인 상태 저장에 실패했습니다.")

            # 군번·DB 등급과 유효 기간을 담은 JWT 발급
            jti = token_urlsafe(24)
            issued_at = int(time())
            expires_at = issued_at + settings.JWT_EXPRIE_MIN * 60
            token = _jwt.encode(
                {
                    "sub": member_no,
                    "role": user["grade"].lower(),
                    "iat": issued_at,
                    "exp": expires_at,
                    "jti": jti,
                },
                settings.JWT_SECRET.get_secret_value(),
                algorithm="HS256",
            )

            # 로그인 상태 저장 후 만료 세션 정리 및 새 토큰 등록
            with _lock:
                conn.commit()
                for session_id, (_, session_expires_at) in list(_sessions.items()):
                    if session_expires_at <= issued_at:
                        del _sessions[session_id]
                _sessions[jti] = (member_no, expires_at)

            return LoginResponse(message="로그인에 성공했습니다.", access_token=token)

    except oracledb.Error:
        return error_response(503, "DB 처리에 실패했습니다.")
    except jwt.PyJWTError:
        return error_response(503, "인증 토큰 발급에 실패했습니다.")


def logout(
    credentials: HTTPAuthorizationCredentials | None,
) -> LogoutResponse | JSONResponse:
    # Authorization 헤더가 없거나 Bearer 토큰이 없으면 401 응답
    if credentials is None or credentials.scheme.lower() != "bearer":
        return error_response(401, "인증 토큰이 필요합니다.")

    # 잠금 안에서 현재 토큰 검증 및 jti 제거
    with _lock:
        claims = _active_claims(credentials.credentials)

        if claims is None:
            return error_response(401, "유효하지 않은 토큰입니다.")

        del _sessions[claims["jti"]]

        return LogoutResponse(success=True, message="로그아웃되었습니다.")


def _active_claims(token: str) -> dict | None:
    # JWT 서명·만료 시각·필수 클레임 확인
    try:
        claims = _jwt.decode(
            token,
            settings.JWT_SECRET.get_secret_value(),
            algorithms=["HS256"],
            options={"require": ["sub", "role", "iat", "exp", "jti"]},
        )
    except jwt.PyJWTError:
        return None

    # 활성 세션에 등록된 토큰만 허용
    with _lock:
        if _sessions.get(claims["jti"]) != (claims["sub"], claims["exp"]):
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
            return RegistResponse(
                success=True,
                message="회원가입이 완료되었습니다. 관리자 승인 후 이용가능합니다.",
            )
    except oracledb.IntegrityError as e:
        (error,) = e.args
        if error.code == 1:
            return error_response(409, "이미 가입된 군번입니다.")
        return error_response(503, "DB 무걸성 오류 발생")
    except oracledb.Error:
        return error_response(503, "DB 처리 실패")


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
        "death_dt": None,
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
        "death_dt": None,
    }


def error_response(code: int, message: str) -> JSONResponse:
    body = AuthErrorResponse(message=message)
    headers = {"WWW-Authenticate": "Bearer"} if code == 401 else {}
    return JSONResponse(status_code=code, content=body.model_dump(), headers=headers)
