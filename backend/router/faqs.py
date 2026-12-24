# FAQ 컨트롤러

from router.deps import require_login
from fastapi import APIRouter, Depends

from schema.faqs_schemas import FAQSummary, FAQResponse
from service import faq_service
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/faqs", tags=["faqs"], dependencies=[Depends(require_login)])

@router.get("", operation_id="API-15", summary="FAQ 목록 조회", response_model=FAQResponse,
            responses={404: {"description": "FAQs not found"}},
            openapi_extra={"faq_ids": "user_faq_01"})
async def get_faqs():
    return faq_service.get_faqs()

@router.get("/{faq_id}", operation_id="API-16", summary="FAQ 상세 조회", response_model=FAQSummary,
            responses={404: {"description": "FAQ 없음"}},
            openapi_extra={"faq_ids": "user_faq_02"})
async def select_faq(faq_id: int):
    return faq_service.select_faq(faq_id)