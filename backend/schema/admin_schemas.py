from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


#=============================
# 1. 공통
#=============================

# 등록, 수정, 삭제 결과
class AdminResponse(BaseModel):
    success: bool
    message: str


#=============================
# 2. 회원
#=============================

# 목록의 한 줄
class UserSummary(BaseModel):
    member_no: str = Field(description="군번")
    name: str = Field(description="이름")
    rank: str = Field(description="계급")
    unit_name: str = Field(description="부대명")
    reg_dt: datetime = Field(description="가입 신청일")
    grade: Literal["user", "admin", "super"] = Field(description="권한")
    status: Literal["pending", "approved", "locked"] = Field(description="승인 대기, 승인, 잠금")

# 화면 위쪽의 상태별 회원 수
class UserCounts(BaseModel):
    pending: int
    approved: int
    locked: int

# 목록 조회
class UsersResponse(BaseModel):
    users: list[UserSummary]
    counts: UserCounts
    total: int
    page: int
    page_size: int

# 상세 조회
class UserDetail(UserSummary):
    gender: Literal["M", "F"] = Field(description="성별")
    birth_dt: date = Field(description="생년월일")
    login_fail_cnt: int = Field(description="로그인 실패 횟수")
    death_dt: date | None = Field(description="사망일자")

# 잠금
class LockUserRequest(BaseModel):
    death_dt: date | None = Field(default=None, description="사망일자 (사망 때문에 잠글 때만 입력)")


#=============================
# 3. 드론
#=============================

# 등록
class CreateDroneRequest(BaseModel):
    drone_name: str = Field(min_length=1, max_length=50, pattern=r"\S", description="드론 이름")
    status: Literal[0, 1, 2] = Field(default=0, description="0 미사용, 1 사용중, 2 복귀중")
    area_id: int | None = Field(default=None, ge=0, le=999, description="배치할 작전지 번호")

class CreateDroneResponse(AdminResponse):
    drone_id: str = Field(description="새로 만든 드론 번호")

# 상태 변경
class UpdateDroneRequest(BaseModel):
    status: Literal[0, 1, 2] = Field(description="0 미사용, 1 사용중, 2 복귀중")


#=============================
# 4. 작전지
#=============================

# 목록의 한 줄
class AdminArea(BaseModel):
    area_id: int = Field(description="작전지 번호")
    area_name: str = Field(description="작전지 이름")
    area_info: str | None = Field(description="작전지 설명")
    drone_id: str | None = Field(description="배치된 드론 번호")
    drone_name: str | None = Field(description="배치된 드론 이름")

# 목록 조회
class AreasResponse(BaseModel):
    areas: list[AdminArea]
    total: int

# 등록과 수정
class AreaRequest(BaseModel):
    area_name: str = Field(min_length=1, max_length=50, pattern=r"\S", description="작전지 이름")
    area_info: str | None = Field(default=None, max_length=200, description="작전지 설명")

class CreateAreaResponse(AdminResponse):
    area_id: int = Field(description="새로 만든 작전지 번호")


#=============================
# 5. 공지사항, FAQ
#=============================

# 등록과 수정 (FAQ는 title이 질문, content가 답변)
class BoardRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200, pattern=r"\S", description="제목")
    content: str = Field(min_length=1, max_length=5000, pattern=r"\S", description="내용")
