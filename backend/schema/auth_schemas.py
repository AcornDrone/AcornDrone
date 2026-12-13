from pydantic import BaseModel, Field, SecretStr

# 로그인 화면에서 입력받는 군번, 비밀번호, 암구호
class LoginRequest(BaseModel):
    user_id: str
    password: SecretStr
    passphrase: SecretStr

class LoginResponse(BaseModel):
    success: bool
    message: str


if __name__ == "__main__":
    data = LoginRequest(user_id="user01", password="1234", passphrase="abcd")
    print(data)