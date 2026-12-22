# 마이페이지 컨트롤러

from fastapi import APIRouter

from router.deps import CurrentMember

router = APIRouter(prefix="/api/mypage", tags=["mypage"])



# 본인 탈퇴: 탈퇴할 사람은 주소나 쿼리가 아니라 로그인 토큰으로 정한다
@router.delete("/me", operation_id="API-04", summary="본인 탈퇴", response_model=None,
               responses={401: {"description": "로그인 필요"}})
async def delete_account(member_no: CurrentMember):
    # TODO: 서비스 담당이 탈퇴 함수를 만들면 연결 (member_no = 로그인한 사람의 군번)
    pass