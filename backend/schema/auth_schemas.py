from pydantic import BaseModel, Field, SecretStr

# 로그인 화면에서 입력받는 군번, 비밀번호, 암구호
class LoginRequest(BaseModel):
    user_id: str
    password: SecretStr
    passphrase: SecretStr

class LoginResponse(BaseModel):
    success: bool
    message: str


# 로그아웃
class LogoutRequest(BaseModel):
    user_id: str

class LogoutResponse(BaseModel):
    success: bool
    message: str
    
# 회원가입
class RegisterRequest(BaseModel):
    user_id: str
    password: SecretStr

class RegisterResponse(BaseModel):
    success: bool
    message: str



if __name__ == "__main__":
    data = LoginRequest(user_id="user01", password="1234", passphrase="abcd")
    print(data)