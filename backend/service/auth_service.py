
#=============================================
# test data
from time import monotonic
from threading import Lock

from schema.auth_schemas import LoginRequest, LoginResponse
from core.security import hash_password, verify_password

ATTEMPTS = 3
LOCK_SECONDS = 15

login_lock = Lock()

users = {
    "user01": {
        "password": hash_password("1234"),
        "passphrase": hash_password("abcd"),
        "is_approved": True,
        "is_locked" : False,
        "failed_attempts": 0,
        "locked_until": 0.0
    },

    "user02": {
        "password": hash_password("1234"),
        "passphrase": hash_password("abcd"),
        "is_approved": False,
        "is_locked": False,
        "failed_attempts": 0,
        "locked_until": 0.0
    },

    "user03": {
        "password": hash_password("1234"),
        "passphrase": hash_password("abcd"),
        "is_approved": True,
        "is_locked": True,
        "failed_attempts": 0,
        "locked_until": 0.0
    }
}
#=============================================




from schemas.auth_schemas import LoginRequest, LoginResponse

def login(data:LoginRequest) ->LoginResponse:
    
    print("login ing...")
    with login_lock:
        user = users.get(data.user_id)
        if user is None:
            return LoginResponse(success=False, message="로그인 정보가 일치하지 않습니다.")

        if user["is_locked"]:
            return LoginResponse(success=False, message="Locked Account")

        now = monotonic()

        if now < user["locked_until"]:
            return LoginResponse(success=False, message="Login Attempt Over")
        if user["locked_until"]>0:
            user["failed_attempts"] = 0
            user["locked_until"] = 0.0

        password_valid = verify_password(data.password.get_secret_value(), user["password"])
        passphrase_valid = verify_password(data.passphrase.get_secret_value(), user["passphrase"])
        # password_valid = verify_password(data.password, user["password"])
        # passphrase_valid = verify_password(data.passphrase, user["passphrase"])
        
        if not password_valid or not passphrase_valid:
            user["failed_attempts"] +=1

            if user["failed_attempts"] >= ATTEMPTS:
                user["locked_until"] = monotonic() + LOCK_SECONDS
                return LoginResponse(success=False, message="failure over 3")

            return LoginResponse(success=False, message="not correct password or passphrase")
        if not user["is_approved"]:
            return LoginResponse(success=False, message="waiting admin approve")

        user["failed_attempts"] = 0
        user["locked_until"] = 0.0

        
        return LoginResponse(success=True, message="Success Login")




