from pydantic import BaseModel, Field
from datetime import datetime


# 상세 조회
class NoticeDetail(BaseModel):
    board_id: int = Field(description="게시글 번호")
    title: str = Field(description="제목")
    content: str = Field(description="내용")
    reg_dt: datetime = Field(description="작성일시")

# 목록의 한 줄
class NoticeSummary(BaseModel):
    board_id: int = Field(description="게시글 번호")
    title: str = Field(description="제목")
    reg_dt: datetime = Field(description="작성일시")

# 목록 조회
class NoticesResponse(BaseModel):
    board: list[NoticeSummary]
    total: int
    page: int
    page_size: int
