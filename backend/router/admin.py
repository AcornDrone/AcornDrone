# 관리자 컨트롤러

from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates
import logging

from router.deps import require_admin

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/admin", tags=["admin"],
                   dependencies=[Depends(require_admin)])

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

## admin을 따로 모아두는게 맞는지 아니면 admin_router를 만들어서 각 탭에 배치하는게 맞는지


# 유저 탈퇴 처리(요구사항 정의서 수정 권장, user_mypage_02로 하던지 admin_user_06으로 하던지)
@router.delete("/users/{user_id}", operation_id="API-05", summary="회원 탈퇴 처리", response_model=None,
               responses={404: {"description": "Users not found"}},
               openapi_extra={"admin_ids": "user_mypage_01"})
async def delete_users(user_id: str):
    pass

# 유저 조회
@router.get("/users", operation_id="API-23", summary="회원 목록 조회", response_model=None,
            responses={404: {"description": "Users not found"}},
            openapi_extra={"admin_ids": "admin_user_01"})
async def get_users():
    pass

# 회원 가입 승인
@router.patch("/users/{user_id}/approval", operation_id="API-24", summary="회원 가입 승인", response_model=None,
            responses={404: {"description": "User not found"}},
            openapi_extra={"admin_ids": "admin_user_02"})
async def approve_user(user_id: str):
    pass

# 회원 상세 정보
@router.get("/users/{user_id}", operation_id="API-25", summary="회원 상세 조회", response_model=None,
            responses={404: {"description": "User not found"}},
            openapi_extra={"admin_ids": "admin_user_03"})
async def get_user_details(user_id: str):
    pass

# 회원 잠금
@router.patch("/users/{user_id}/lock", operation_id="API-26", summary="회원 잠금", response_model=None,
            responses={404: {"description": "User not found"}},
            openapi_extra={"admin_ids": "admin_user_04"})
async def lock_user(user_id: str):
    pass

# 회원 잠금 해제
@router.patch("/users/{user_id}/unlock", operation_id="API-27", summary="회원 잠금 해제", response_model=None,
            responses={404: {"description": "User not found"}},
            openapi_extra={"admin_ids": "admin_user_05"})
async def unlock_user(user_id: str):
    pass




# 드론 기체 등록/삭제
@router.post("/drones", operation_id="API-28", summary="드론 기체 등록", response_model=None,
             responses={404: {"description": "User not found"}},
            openapi_extra={"admin_ids": "admin_manager_01"})
async def create_drone():
    pass

@router.delete("/drones/{drone_id}", operation_id="API-29", summary="드론 기체 삭제", response_model=None,
                responses={404: {"description": "Drone not found"}},
                openapi_extra={"admin_ids": "admin_manager_02"})
async def delete_drone(drone_id: str):
    pass




# 드론 명령 사이드탭
@router.get("/demo/zones", operation_id="API-30", summary="작전 구역 목록 조회", response_model=None,
                responses={404: {"description": "Zones not found"}},
                openapi_extra={"admin_ids": "admin_mission_01"})
async def get_demo_zones():
    pass

@router.post("/demo/zones", operation_id="API-31", summary="작전 구역 등록", response_model=None,
                responses={404: {"description": "Zones not found"}},
                openapi_extra={"admin_ids": "admin_mission_02"})
async def create_demo_zones():
    pass

@router.patch("/demo/zones/{zone_id}", operation_id="API-32", summary="작전 구역 수정", response_model=None,
                responses={404: {"description": "Zones not found"}},
                openapi_extra={"admin_ids": "admin_mission_03"})
async def update_demo_zones(zone_id: int):
    pass

@router.delete("/demo/zones/{zone_id}", operation_id="API-33", summary="작전 구역 삭제", response_model=None,
                responses={404: {"description": "Zones not found"}},
                openapi_extra={"admin_ids": "admin_mission_04"})
async def delete_demo_zones(zone_id: int):
    pass



@router.post("/notice", operation_id="API-34", summary="공지 작성", response_model=None,
                responses={404: {"description": "Notices not found"}},
                openapi_extra={"admin_ids": "admin_notice_01"})
async def create_notice():
    pass


@router.patch("/notice/{notice_id}", operation_id="API-35", summary="공지 수정", response_model=None,
                responses={404: {"description": "Notices not found"}},
                openapi_extra={"admin_ids": "admin_notice_02"})
async def update_notice(notice_id: int):
    pass


@router.delete("/notice/{notice_id}", operation_id="API-36", summary="공지 삭제", response_model=None,
                responses={404: {"description": "Notices not found"}},
                openapi_extra={"admin_ids": "admin_notice_03"})
async def delete_notice(notice_id: int):
    pass

@router.post("/faqs", operation_id="API-37", summary="FAQ 작성", response_model=None,
                responses={404: {"description": "Faqs not found"}},
                openapi_extra={"admin_ids": "admin_faqs_01"})
async def create_faqs():
    pass


@router.patch("/faqs/{faqs_id}", operation_id="API-38", summary="FAQ 수정", response_model=None,
                responses={404: {"description": "Faqs not found"}},
                openapi_extra={"admin_ids": "admin_faqs_02"})
async def update_faqs(faqs_id: int):
    pass


@router.delete("/faqs/{faqs_id}", operation_id="API-39", summary="FAQ 삭제", response_model=None,
                responses={404: {"description": "Faqs not found"}},
                openapi_extra={"admin_ids": "admin_faqs_03"})
async def delete_faqs(faqs_id: int):
    pass