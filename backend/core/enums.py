from enum import StrEnum

class AccountStatus(StrEnum):
    PENDING = "승인대기"
    ACTIVE = "정상"
    LOCKED = "계정잠금"
    REJECTED = "가입거절"
    INACTIVE = "비활성화"