"""실습 DTO용 숫자 등급과 실제 운영 권한을 분리한다."""

from enum import Enum, StrEnum


class Role(StrEnum):  # (가칭) db/01_drone_db.sql 기준
    USER = "user"
    ADMIN = "admin"
    SUPER = "super"


class UserGrade(Enum):
    """기존 DTO 호환 전용. 운영 권한으로 변환하거나 자동 승급하지 않는다."""

    BASIC = (10, "일반 회원")
    SILVER = (20, "우수 회원")
    GOLD = (30, "최우수 회원")

    def __init__(self, code, description):
        self.code, self.description = code, description

    @classmethod
    def from_code(cls, code):
        for grade in cls:
            if grade.code == code:
                return grade
        raise ValueError("잘못된 회원 등급")

    def next_grade(self):
        return {self.BASIC: self.SILVER, self.SILVER: self.GOLD}.get(self)
