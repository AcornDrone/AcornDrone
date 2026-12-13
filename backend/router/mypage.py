# 마이페이지 컨트롤러

from fastapi import APIRouter

router = APIRouter(prefix="/api/mypage", tags=["mypage"])



# 본인 탈퇴
@router.post("/me",operation_id="API-04")
async def delete_account(user_id: str):
    pass