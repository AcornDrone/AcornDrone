# 관리자 컨트롤러

from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path as PathParam, Query, Request
from fastapi.templating import Jinja2Templates
import logging

from router.deps import require_admin
from schema.admin_schemas import *
from service import admin_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/admin", tags=["admin"],
                   dependencies=[Depends(require_admin)])

# 로그인한 관리자의 군번이 필요한 API에서 쓰는 타입
AdminMember = Annotated[str, Depends(require_admin)]
# 주소에 들어오는 드론 번호는 소문자 32자만 받는다
DroneId = Annotated[str, PathParam(pattern=r"^[0-9a-f]{32}$")]

page_router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory=Path(__file__).resolve().parents[2] / "frontend")


@page_router.get("/admin")
def admin_page(request: Request):
    return templates.TemplateResponse(request=request, name="admin.html")


@page_router.get("/admin-assets")
def admin_assets_page(request: Request):
    return templates.TemplateResponse(request=request, name="admin-assets.html")


@page_router.get("/admin-content")
def admin_content_page(request: Request):
    return templates.TemplateResponse(request=request, name="admin-content.html")


@page_router.get("/admin-reports")
def admin_reports_page(request: Request):
    return templates.TemplateResponse(request=request, name="admin-reports.html")


#=============================
# 1. 회원
#=============================
@router.get("/users", operation_id="API-23", summary="회원 목록 조회", response_model=UsersResponse,
            openapi_extra={"admin_ids": "admin_user_01"})
def get_users(
    status: Literal["pending", "approved", "locked"] | None = None,
    keyword: str | None = Query(None, max_length=50, description="군번, 이름, 부대명 검색"),
    page: int = Query(1, ge=1),
):
    return admin_service.get_users(status, keyword, page)

@router.patch("/users/{user_id}/approval", operation_id="API-24", summary="회원 가입 승인", response_model=AdminResponse,
              responses={404: {"description": "회원 없음"}, 409: {"description": "승인 대기 회원이 아님"}},
              openapi_extra={"admin_ids": "admin_user_02"})
def approve_user(user_id: str):
    return admin_service.approve_user(user_id)

@router.get("/users/{user_id}", operation_id="API-25", summary="회원 상세 조회", response_model=UserDetail,
            responses={404: {"description": "회원 없음"}},
            openapi_extra={"admin_ids": "admin_user_03"})
def select_user(user_id: str):
    return admin_service.select_user(user_id)

@router.patch("/users/{user_id}/lock", operation_id="API-26", summary="회원 잠금", response_model=AdminResponse,
              responses={404: {"description": "회원 없음"}, 409: {"description": "본인이거나 이미 잠긴 회원"}},
              openapi_extra={"admin_ids": "admin_user_04"})
def lock_user(user_id: str, data: LockUserRequest, member_no: AdminMember):
    return admin_service.lock_user(user_id, data, member_no)

@router.patch("/users/{user_id}/unlock", operation_id="API-27", summary="회원 잠금 해제", response_model=AdminResponse,
              responses={404: {"description": "회원 없음"}, 409: {"description": "잠긴 회원이 아님"}},
              openapi_extra={"admin_ids": "admin_user_05"})
def unlock_user(user_id: str):
    return admin_service.unlock_user(user_id)


#=============================
# 2. 드론
#=============================
@router.post("/drones", operation_id="API-28", summary="드론 등록", response_model=CreateDroneResponse,
             responses={404: {"description": "작전지 없음"}, 409: {"description": "이미 드론이 있는 작전지"}},
             openapi_extra={"admin_ids": "admin_manager_01"})
def create_drone(data: CreateDroneRequest):
    return admin_service.create_drone(data)

@router.patch("/drones/{drone_id}", operation_id="API-41", summary="드론 상태 변경", response_model=AdminResponse,
              responses={404: {"description": "기체 없음"}},
              openapi_extra={"admin_ids": "admin_manager_01"})
def update_drone(drone_id: DroneId, data: UpdateDroneRequest):
    return admin_service.update_drone(drone_id, data)

@router.delete("/drones/{drone_id}", operation_id="API-29", summary="드론 삭제", response_model=AdminResponse,
               responses={404: {"description": "기체 없음"}, 409: {"description": "미사용 상태가 아님"}},
               openapi_extra={"admin_ids": "admin_manager_02"})
def delete_drone(drone_id: DroneId):
    return admin_service.delete_drone(drone_id)


#=============================
# 3. 작전지
#=============================
@router.get("/areas", operation_id="API-30", summary="작전지 목록 조회", response_model=AreasResponse,
            openapi_extra={"admin_ids": "admin_mission_01"})
def get_areas():
    return admin_service.get_areas()

@router.post("/areas", operation_id="API-31", summary="작전지 등록", response_model=CreateAreaResponse,
             responses={409: {"description": "이미 있는 이름"}},
             openapi_extra={"admin_ids": "admin_mission_02"})
def create_area(data: AreaRequest):
    return admin_service.create_area(data)

@router.patch("/areas/{area_id}", operation_id="API-32", summary="작전지 수정", response_model=AdminResponse,
              responses={404: {"description": "작전지 없음"}, 409: {"description": "이미 있는 이름"}},
              openapi_extra={"admin_ids": "admin_mission_03"})
def update_area(area_id: int, data: AreaRequest):
    return admin_service.update_area(area_id, data)

@router.delete("/areas/{area_id}", operation_id="API-33", summary="작전지 삭제", response_model=AdminResponse,
               responses={404: {"description": "작전지 없음"}, 409: {"description": "드론이 배치된 작전지"}},
               openapi_extra={"admin_ids": "admin_mission_04"})
def delete_area(area_id: int):
    return admin_service.delete_area(area_id)


#=============================
# 4. 공지사항
#=============================
@router.post("/notices", operation_id="API-34", summary="공지사항 등록", response_model=AdminResponse,
             openapi_extra={"admin_ids": "admin_notice_01"})
def create_notice(data: BoardRequest, member_no: AdminMember):
    return admin_service.create_notice(data, member_no)

@router.patch("/notices/{notice_id}", operation_id="API-35", summary="공지사항 수정", response_model=AdminResponse,
              responses={404: {"description": "공지사항 없음"}},
              openapi_extra={"admin_ids": "admin_notice_02"})
def update_notice(notice_id: int, data: BoardRequest):
    return admin_service.update_notice(notice_id, data)

@router.delete("/notices/{notice_id}", operation_id="API-36", summary="공지사항 삭제", response_model=AdminResponse,
               responses={404: {"description": "공지사항 없음"}},
               openapi_extra={"admin_ids": "admin_notice_03"})
def delete_notice(notice_id: int):
    return admin_service.delete_notice(notice_id)


#=============================
# 5. FAQ
#=============================
@router.post("/faqs", operation_id="API-37", summary="FAQ 등록", response_model=AdminResponse,
             openapi_extra={"admin_ids": "admin_faq_01"})
def create_faq(data: BoardRequest, member_no: AdminMember):
    return admin_service.create_faq(data, member_no)

@router.patch("/faqs/{faq_id}", operation_id="API-38", summary="FAQ 수정", response_model=AdminResponse,
              responses={404: {"description": "FAQ 없음"}},
              openapi_extra={"admin_ids": "admin_faq_02"})
def update_faq(faq_id: int, data: BoardRequest):
    return admin_service.update_faq(faq_id, data)

@router.delete("/faqs/{faq_id}", operation_id="API-39", summary="FAQ 삭제", response_model=AdminResponse,
               responses={404: {"description": "FAQ 없음"}},
               openapi_extra={"admin_ids": "admin_faq_03"})
def delete_faq(faq_id: int):
    return admin_service.delete_faq(faq_id)


#=============================
# 6. 작전 상황 보고
#=============================
@router.delete("/reports/{report_id}", operation_id="API-42", summary="보고서 삭제 (관리자)", response_model=AdminResponse,
               responses={404: {"description": "보고서 없음"}},
               openapi_extra={"admin_ids": "admin_report_05"})
def delete_report(report_id: int):
    return admin_service.delete_report(report_id)
