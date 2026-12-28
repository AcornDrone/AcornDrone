from pathlib import Path
import uvicorn

BASE_DIR = Path(__file__).resolve().parent
BACKEND_DIR = BASE_DIR / "backend"


def main():
    uvicorn.run(app="app_dev:app", app_dir=str(BACKEND_DIR), host="127.0.0.1", port=8000, reload=True)
    
    
if __name__ == "__main__":
    main()
