# 최고 관리자 컨트롤러

from fastapi import APIRouter
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/super_admin", tags=["super_admin"])

# super user / super admin
@router.patch("/users/{user_id}/role", operation_id="API-40", description="super_admin", response_model=None,
            responses={404: {"description": "Users not found"}},
            openapi_extra={"admin_ids": "super_user_01"})
async def update_role():
    pass