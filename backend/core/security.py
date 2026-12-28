import hashlib
import hmac

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def verify_password(plain: str, hashed: str) -> bool:
    if hashed is None:
        return False
    if len(hashed) == 64:
        return hmac.compare_digest(hash_password(plain), hashed)
    # 기존 훈련용 member 테이블 호환: SHA-256이 아닌 일반 문자열 비밀번호
    return hmac.compare_digest(plain.encode("utf-8"), hashed.encode("utf-8"))