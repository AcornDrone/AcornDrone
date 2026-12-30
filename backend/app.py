import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response

from router import auth, dashboard, reports, notices, faqs, mypage, admin, super_admin, cctv, drones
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
TEST_IMGS = (
    sorted(
        path
        for path in TEST_IMG_DIR.iterdir()
        if path.is_file() and path.suffix.lower() in (".png", ".jpg", ".jpeg")
    )
    if TEST_IMG_DIR.exists()
    else []
)




logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        logger.info("AI 모델 로딩 시작")
        ai_service.initialize_model()
        logger.info("AI 모델 로딩 완료")
    except (FileNotFoundError, ModuleNotFoundError) as exc:
        logger.warning("AI 모델 또는 의존성을 찾을 수 없어 모델 없이 서버를 시작합니다: %s", exc)
    try:
        yield
    finally:
        ai_service.release_model()
        logger.info("AI 모델 종료")
    
app = FastAPI(
    title="Drone Backend API",
    version="0.1.0",
    description="Weather Robust Object Detection for Drones",
    openapi_tags=None,
    lifespan=lifespan
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(cctv.router)
app.include_router(drones.router)

# app.include_router(reports.router)
# app.include_router(notices.router)
# app.include_router(faqs.router)
# app.include_router(mypage.router)
# app.include_router(admin.router)
# app.include_router(super_admin.router)




@app.get("/", include_in_schema=False)
def root():
    logger.info("Root endpoint called")
    return FileResponse(FRONT_DIR / "login.html", media_type="text/html")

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

@app.get("/api/test/count", tags=["Test"])
def get_image_count():
    return {"count": len(TEST_IMGS)}
    
@app.get("/api/test/input_img/{idx}", tags=["Test"])
def test_input_image(idx:int):
    if not 0 <= idx < len(TEST_IMGS):
        raise HTTPException(status_code=404, detail="이미지를 찾을 수 없습니다.")
    image_path = TEST_IMGS[idx]
    return FileResponse(path=image_path)

@app.get("/api/test/restored_img/{idx}", tags=["Test"])
def test_restored_image(idx:int):
    if not 0 <= idx < len(TEST_IMGS):
        raise HTTPException(status_code=404, detail="원본 이미지가 없습니다.")
    image_path = TEST_IMGS[idx]
    
    try:
        restored_img, weather_label = ai_service.restore_pil(image_path)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    
    buffer = BytesIO()
    restored_img.save(buffer, format="PNG")
    
    return Response(content=buffer.getvalue(), media_type="image/png")

def generate_frames(image_paths):
    while True:
        for image_path in image_paths:
            with Image.open(image_path) as img:
                input_img = img.convert("RGB")
            
            start = time.perf_counter()

            restored_img, weather_label = ai_service.restore_pil(image_path)

            elapsed = time.perf_counter() - start

            logger.info(f"처리 시간: {elapsed * 1000:.2f}ms")
            logger.info(f"예상 FPS: {1 / elapsed:.2f}")
            
            w,h = input_img.size
            
            combined_img = Image.new("RGB", (w*2,h))
            combined_img.paste(input_img,(0,0))
            combined_img.paste(restored_img, (w,0))
            buffer = BytesIO()
            combined_img.save(buffer, format="PNG")
            
            yield (
                b"--frame\r\n"
                b"Content-Type: image/png\r\n\r\n"
                + buffer.getvalue()
                + b"\r\n"
            )    
            time.sleep(1)
            

@app.get("/api/test/stream", tags=["Test"])
def test_stream():
    if not TEST_IMGS:
        raise HTTPException(status_code=404, detail="이미지를 찾을 수 없습니다.")
    if ai_service.model is None:
        raise HTTPException(status_code=503, detail="AI 모델이 로드되지 않았습니다.")

    return StreamingResponse(generate_frames(TEST_IMGS), media_type="multipart/x-mixed-replace; boundary=frame")