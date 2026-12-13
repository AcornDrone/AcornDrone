
#=============================================
# test data
from time import monotonic
from threading import Lock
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




from schema.auth_schemas import LoginRequest, LoginResponse, LogoutRequest, LogoutResponse, RegisterRequest, RegisterResponse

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



#미완
def logout(data: LogoutRequest) -> LogoutResponse:
    print("logout ing...")
    user = users.get(data.user_id)
    if user is None:
        return LogoutResponse(success=False, message="로그인 정보가 일치하지 않습니다.")
    
    # Perform logout logic here (e.g., invalidate session, token, etc.)
    return LogoutResponse(success=True, message="Success Logout")

    # logout이 실패하는 경우?
    
# 미완(관리자 승인 필요)
def register(data: RegisterRequest) -> RegisterResponse:
    print("register ing...")
    if data.user_id in users:
        return RegisterResponse(success=False, message="이미 존재하는 사용자입니다.")
    
    # Hash the password before storing it
    hashed_password = hash_password(data.password.get_secret_value())
    
    # Store the new user in the users dictionary
    users[data.user_id] = {
        "password": hashed_password,
        "passphrase": "",  # You can set a default passphrase or handle it differently
        "is_approved": False,  # New users might need admin approval
        "is_locked": True,
        "failed_attempts": 0,
        "locked_until": 0.0
    }
    # 일단 is_locked를 true로 시작해놓긴 했는데 is_approved가 있어서 둘다 False로 시작해도 될듯. 혹시모르니 이중으로 해둠
    
    
    
    return RegisterResponse(success=True, message="회원가입이 완료되었습니다. 관리자 승인 후 이용가능합니다.")