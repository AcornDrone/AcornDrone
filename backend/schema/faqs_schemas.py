from pydantic import BaseModel, Field
from datetime import datetime


# 상세 조회
class FAQDetail(BaseModel):
    board_id: int = Field(description="게시글 번호")
    title: str = Field(description="질문")
    content: str = Field(description="답변")
    reg_dt: datetime = Field(description="작성일시")

# 목록의 한 줄
class FAQSummary(BaseModel):
    board_id: int = Field(description="게시글 번호")
    title: str = Field(description="질문")
    reg_dt: datetime = Field(description="작성일시")

# 목록 조회
class FAQResponse(BaseModel):
    board: list[FAQSummary]
    total: int
    page: int
    page_size: int
