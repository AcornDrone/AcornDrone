import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from router import auth, dashboard, reports, notices, faqs, mypage, admin, super_admin
# popup, db, ai
from core.database import DBConnection

from contextlib import asynccontextmanager
from service import ai_service

BASE_DIR = Path(__file__).resolve().parent.parent
FRONT_DIR = BASE_DIR / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("AI 모델 로딩 시작")
    ai_service.initialize_model()
    
    print("AI 모델 로딩 완료")
    try:
        yield
    finally:
        ai_service.release_model()
        print("AI 모델 종료")
    

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Drone Backend API",
    version="0.1.0",
    description="Weather Robust Object Detection for Drones",
    openapi_tags=None,
    lifespan=lifespan
)

app.include_router(auth.router)
app.include_router(dashboard.router)
# app.include_router(cctv.router)

app.include_router(reports.router)
app.include_router(notices.router)
app.include_router(faqs.router)
app.include_router(mypage.router)
app.include_router(admin.router)
app.include_router(super_admin.router)




@app.get("/", include_in_schema=False)
def root():
    logger.info("Root endpoint called")
    # return {"front": str(FRONT_DIR / "drone_ex.html")}
    return FileResponse(FRONT_DIR / "drone_ex.html", media_type="text/html")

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