# FAQ 컨트롤러

from pathlib import Path

from fastapi import APIRouter, Depends, Query, Request
from fastapi.templating import Jinja2Templates
from router.deps import require_login
from service import faq_service

from schema.faqs_schemas import FAQResponse, FAQDetail

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/faqs", tags=["faqs"], dependencies=[Depends(require_login)])

page_router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory=Path(__file__).resolve().parents[2] / "frontend")


@page_router.get("/faq")
def faq_page(request: Request):
    return templates.TemplateResponse(request=request, name="faq.html")

@router.get("", operation_id="API-16", summary="FAQ 목록 조회", response_model=FAQResponse,
            openapi_extra={"faq_ids": "user_faq_01"})
def get_faqs(page: int=Query(1,ge=1)):
    return faq_service.get_faqs(page)

@router.get("/{faq_id}", operation_id="API-17", summary="FAQ 상세 조회", response_model=FAQDetail,
            responses={404: {"description": "FAQ 없음"}},
            openapi_extra={"faq_ids": "user_faq_02"})
def select_faq(faq_id: int):
    return faq_service.select_faq(faq_id)
