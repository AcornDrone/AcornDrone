import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

# from router import auth, dashboard, reports, notices, faqs, mypage, admin, super_admin
from router import admin, auth, cctv, dashboard, drones, faqs, mypage, notices, reports
# popup, db, ai
from core.database import DBConnection

BASE_DIR = Path(__file__).resolve().parent.parent
FRONT_DIR = BASE_DIR / "frontend"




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
app.include_router(drones.page_router)
app.include_router(reports.page_router)
app.include_router(notices.page_router)
app.include_router(faqs.page_router)
app.include_router(mypage.page_router)
app.include_router(admin.page_router)

# html이 불러 쓰는 css, js 폴더
app.mount("/css", StaticFiles(directory=FRONT_DIR / "css"), name="css")
app.mount("/js", StaticFiles(directory=FRONT_DIR / "js"), name="js")

ALLOWED_HTML_FILES = frozenset({
    "login.html",
    "dashboard.html",
    "cctv.html",
    "location.html",
    "reports.html",
    "notices.html",
    "faq.html",
    "mypage.html",
    "admin.html",
    "admin-assets.html",
    "admin-content.html",
    "admin-reports.html",
    "sidebar.html",
})


@app.get("/dashboard-main.mock.json", include_in_schema=False)
def dashboard_mock_json():
    return FileResponse(FRONT_DIR / "dashboard-main.mock.json", media_type="application/json")


@app.get("/{page_name}.html", include_in_schema=False)
def static_html_page(page_name: str):
    filename = f"{page_name}.html"
    if filename not in ALLOWED_HTML_FILES:
        raise HTTPException(status_code=404, detail="페이지를 찾을 수 없습니다.")
    return FileResponse(FRONT_DIR / filename, media_type="text/html")

# app.include_router(reports.router)
# app.include_router(notices.router)
# app.include_router(faqs.router)
# app.include_router(mypage.router)
# app.include_router(admin.router)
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
