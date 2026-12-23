from pydantic import BaseModel, Field
from typing import Literal
from datetime import date

from cctv_schemas import DroneSummary

class ReportSummary(BaseModel):
    board_id: int = Field(ge=1, le=10^10, description="게시글 번호")
    member_no: str = Field(min_length=1, max_length=11, pattern=r"\S", description="군번")
    board_type: str = Field(description="상황보고, 공지, FAQ 등")
    title: str = Field(max_length=20, description="제목")
    content: str = Field(max_length=200, description="내용")
    reg_dt: date = Field(description="작성일시")
    mod_dt: date | None = Field(description="수정일시")

class ReportResponse(BaseModel):
    board: list[ReportSummary]

    
# 작전상황 보고 등록과 수정을 이 request/response로 공유해도 되는지
class CreateReportRequest(BaseModel):
    board_id: int = Field(ge=1, le=10^10, description="게시글 번호")
    member_no: str = Field(min_length=1, max_length=11, pattern=r"\S", description="군번")
    board_type: str = Field(description="상황보고, 공지, FAQ 등")
    title: str = Field(max_length=20, description="제목")
    drone: DroneSummary = Field(description="대상 기체")
    content: str = Field(max_length=200, description="내용")

class UpdateReportRequest(BaseModel):
    pass

class CreateReportResponse(BaseModel):
    success: bool
    message: str
    
class UpdateReportResponse(BaseModel):
    success: bool
    message: str
    

class DeleteReportRequest(BaseModel):
    board_id: int = Field(ge=1, le=10^10, description="게시글 번호")
    member_no: str = Field(min_length=1, max_length=11, pattern=r"\S", description="군번")
    board_type: str = Field(description="상황보고, 공지, FAQ 등")
    
class DeleteReportResponse(BaseModel):
    success: bool
    message: str
    del_yn: bool = Field(description="삭제여부")