import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

# from router import auth, dashboard, mypage, admin, super_admin

from router import auth, dashboard, cctv, drones, reports, notices, faqs, admin
# popup, db, ai
from core.database import DBConnection

from contextlib import asynccontextmanager
from service import ai_service

from io import BytesIO
import time

from PIL import Image
from fastapi.responses import StreamingResponse

BASE_DIR = Path(__file__).resolve().parent.parent
FRONT_DIR = BASE_DIR / "frontend"
AI_DIR = BASE_DIR / "ai"
TEST_IMG_DIR = AI_DIR / "test_imgs"
TEST_IMGS = sorted([path for path in TEST_IMG_DIR.iterdir() if path.is_file() and path.suffix.lower() in (".png", ".jpg", ".jpeg")])




logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
    
app = FastAPI(
    title="Drone Backend API",
    version="0.1.0",
    description="Weather Robust Object Detection for Drones",
    openapi_tags=None
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(cctv.router)
app.include_router(drones.router)

# 화면(html) 라우터
app.include_router(auth.page_router)
app.include_router(dashboard.page_router)
app.include_router(cctv.page_router)
app.include_router(reports.page_router)
app.include_router(notices.page_router)
app.include_router(faqs.page_router)
app.include_router(admin.page_router)

# html이 불러 쓰는 css, js 폴더
app.mount("/css", StaticFiles(directory=FRONT_DIR / "css"), name="css")
app.mount("/js", StaticFiles(directory=FRONT_DIR / "js"), name="js")

app.mount("/images", StaticFiles(directory=BASE_DIR / "backend/images", check_dir=False), name="images")

app.include_router(reports.router)
app.include_router(notices.router)
app.include_router(faqs.router)
# app.include_router(mypage.router)
app.include_router(admin.router)
# app.include_router(super_admin.router)




@app.get("/", include_in_schema=False)
def root():
    logger.info("Root endpoint called")
    return RedirectResponse("/login")

@app.get("/health", tags=["System"])
def health():
    return {"status": "OK"}

@app.get("/health/db", tags=["System"])
def health_db():
    with DBConnection.get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1 FROM dual")
            cursor.fetchone()
        return {"db":"ok"}

app.mount("/", StaticFiles(directory=FRONT_DIR), name="front")