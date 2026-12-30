from pydantic import BaseModel, Field
from datetime import datetime


# 상세 조회
class ReportDetail(BaseModel):
    board_id: int = Field(ge=1, le=10**10-1, description="게시글 번호")    
    drone_id: str | None = Field(min_length=1, max_length=32, description="대상 기체 ID")    
    drone_name: str | None = Field(max_length=50)
    title: str = Field(min_length=1, max_length=200, pattern=r"\S", description="제목")
    content: str = Field(min_length=1, max_length=4000, pattern=r"\S", description="내용")
    member_no: str = Field(min_length=1, max_length=11, pattern=r"\S", description="군번")
    reg_dt: datetime = Field(description="작성일시")
    mod_dt: datetime | None = Field(description="수정일시")
    
# 조회 목록
class ReportSummary(BaseModel):
    board_id: int = Field(ge=1, le=10**10-1, description="게시글 번호")    
    title: str = Field(min_length=1, max_length=200, description="제목")
    drone_id: str | None = Field(min_length=1, max_length=32, description="대상 기체 ID")    
    member_no: str = Field(min_length=1, max_length=11, pattern=r"\S", description="군번")
    reg_dt: datetime = Field(description="작성일시")

# 전체 조회
class ReportResponse(BaseModel):
    board: list[ReportSummary]
    total: int
    page: int
    page_size: int

# 등록
# 작전상황 보고 등록과 수정을 이 request/response로 공유해도 되는지
# board_type을 dao에서만 쓰고 여기는 쓰지 않을건지
class CreateReportRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200, pattern=r"\S", description="제목")
    drone_id: str = Field(min_length=1, max_length=32, description="대상 기체 ID")
    content: str = Field(min_length=1, max_length=4000, pattern=r"\S", description="내용")
        

class CreateReportResponse(BaseModel):
    success: bool
    message: str
    board_id: int | None = Field(default=None, description="새로 등록된 게시글 번호")
    
# 수정    
class UpdateReportRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200, pattern=r"\S", description="제목")
    drone_id: str = Field(min_length=1, max_length=32, description="대상 기체 ID")
    content: str = Field(min_length=1, max_length=4000, pattern=r"\S", description="내용")
        

class UpdateReportResponse(BaseModel):
    success: bool
    message: str
    
# 삭제
class DeleteReportResponse(BaseModel):
    success: bool
    message: str
    del_yn: bool = Field(description="삭제여부")
    



