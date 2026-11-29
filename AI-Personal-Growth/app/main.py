from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse, RedirectResponse;
from app.core.config import settings
from app.core.db import init_db
from app.routers import auth, audit, goals, tasks, planner, evidence, capacity, expert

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
app.include_router(expert.router)