import base64
import hashlib
import hmac
import secrets

_SCRYPT_PREFIX = "scrypt$"
_SCRYPT_N = 16384
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_DKLEN = 32
_HEX_CHARS = frozenset("0123456789abcdefABCDEF")


def hash_password(password: str) -> str:
    """솔트 기반 scrypt 해시를 반환한다 (길이 73자, VARCHAR2(100/255) 호환)."""
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_DKLEN,
    )
    salt_b64 = base64.urlsafe_b64encode(salt).decode("ascii").rstrip("=")
    hash_b64 = base64.urlsafe_b64encode(derived).decode("ascii").rstrip("=")
    return f"{_SCRYPT_PREFIX}{salt_b64}${hash_b64}"


def _verify_scrypt(plain: str, hashed: str) -> bool:
    parts = hashed.split("$")
    if len(parts) != 3 or parts[0] != "scrypt":
        return False
    try:
        salt = base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4))
        expected = base64.urlsafe_b64decode(parts[2] + "=" * (-len(parts[2]) % 4))
    except (ValueError, base64.binascii.Error):
        return False
    derived = hashlib.scrypt(
        plain.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=len(expected),
    )
    return hmac.compare_digest(derived, expected)


def verify_password(plain: str, hashed: str) -> bool:
    """scrypt 해시를 검증하고, 기존 DB 시드 호환을 위해 64자리 SHA-256 해시만 추가 허용한다."""
    if not isinstance(plain, str) or not isinstance(hashed, str) or not hashed:
        return False
    if hashed.startswith(_SCRYPT_PREFIX):
        return _verify_scrypt(plain, hashed)
    # 기존 시드 계정 호환(솔트 없는 SHA-256 64자리 hex). 평문 비교 폴백은 허용하지 않는다.
    if len(hashed) == 64 and all(ch in _HEX_CHARS for ch in hashed):
        legacy_sha256 = hashlib.sha256(plain.encode("utf-8")).hexdigest()
        return hmac.compare_digest(legacy_sha256, hashed.lower())
    return False