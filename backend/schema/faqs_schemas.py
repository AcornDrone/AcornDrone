
from pydantic import BaseModel, Field
from datetime import datetime

# 분류? 작성일?
class FAQSummary(BaseModel):
    board_id: int = Field(ge=1, le=10**10-1, description="게시글 번호")
    member_no: str = Field(min_length=1, max_length=11, pattern=r"\S", description="군번")
    title: str = Field(max_length=20, description="질문")
    content: str = Field(max_length=200, description="내용")
    reg_dt: datetime = Field(description="작성일시")
    
class FAQResponse(BaseModel):
    board: list[FAQSummary]


