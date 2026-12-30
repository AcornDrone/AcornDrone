# 최고 관리자 컨트롤러

from fastapi import APIRouter, Depends
import logging

from router.deps import require_super_admin

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/super_admin", tags=["super_admin"],
                   dependencies=[Depends(require_super_admin)])

# super user / super admin
@router.patch("/users/{user_id}/role", operation_id="API-40", summary="회원 권한 변경", response_model=None,
            responses={404: {"description": "Users not found"}},
            openapi_extra={"admin_ids": "super_user_01"})
async def update_role(user_id: str):
    pass