# FAQ 컨트롤러


from fastapi import APIRouter

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/faqs", tags=["faqs"])

@router.get("", operation_id="API-20", summary="FAQ 목록 조회", response_model=None,
            responses={404: {"description": "FAQs not found"}},
            openapi_extra={"faq_ids": "user_faq_01"})
async def get_faqs():
    pass

@router.get("/{faq_id}", operation_id="API-21", summary="FAQ 상세 조회", response_model=None,
            responses={404: {"description": "FAQ not found"}},
            openapi_extra={"faq_ids": "user_faq_02"})
async def get_faq(faq_id: str):
    pass