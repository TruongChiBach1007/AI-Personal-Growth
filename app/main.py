from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse, RedirectResponse;
from app.core.config import settings
from app.core.db import init_db
from app.routers import auth, audit, goals, tasks, planner, evidence, capacity

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="3.0.0",
    description="Backend RESTful API, Động cơ AI & Giao diện Web Tương tác 3 Mục (Phụ trách: Bách)",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"success": False, "data": None, "error": str(exc)}
    )

@app.get("/", response_class=HTMLResponse, include_in_schema=False)
@app.get("/web", response_class=HTMLResponse, tags=["0. Interactive Web UI"])
@app.get("http://localhost:8501", response_class=HTMLResponse, tags=["0. Interactive Web UI"])
def serve_interactive_web_ui():
    """
    Trả về giao diện Web tương tác trực tiếp gồm 3 mục:
    - Mục 1: Bảng Daily To-Do List kèm Đồng hồ Real-time, Tick Done bằng AI Vision (Camera/Kho ảnh) và Thanh tiến độ %.
    - Mục 2: Bảng GitHub Contribution Heatmap 1 tháng (có Back/Forward giữa các tháng).
    - Mục 3: 4 Bảng hình chữ nhật nối nhau: Ngày -> Tuần -> Tháng -> Năm.
    """
    html_file = Path(__file__).resolve().parent / "static" / "index.html"
    return HTMLResponse(content=html_file.read_text(encoding="utf-8"))

@app.get("/health", tags=["0. System Health"])
def health_check():
    return {
        "success": True,
        "data": {
            "status": "healthy",
            "service": settings.PROJECT_NAME,
            "version": "3.0.0",
            "ai_configured": bool(settings.GEMINI_API_KEY)
        },
        "error": None
    }

app.include_router(auth.router)
app.include_router(audit.router)
app.include_router(goals.router)
app.include_router(tasks.router)
app.include_router(planner.router)
app.include_router(evidence.router)
app.include_router(capacity.router)
