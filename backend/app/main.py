from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .config import get_settings
from .database import Base, SessionLocal, engine, get_db
from .routers import (
    admin_router,
    auth_router,
    campus_router,
    chatbot_router,
    navigation_router,
    user_router,
)
from .seed_data import seed_database
from .services.navigation_service import get_predictor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    active_settings = get_settings()
    active_settings.validate_production_security()

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    # Warm up ML walking-time predictor (loads trained Random Forest model + metrics)
    get_predictor()
    logger.info("Startup complete (env=%s)", active_settings.APP_ENV)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="2.0.0",
    description="Intelligent Multilingual Campus Navigation, AI Voice Assistant & DSA Route Optimization API",
    lifespan=lifespan,
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Permissions-Policy", "microphone=(self), geolocation=(self)")
    if get_settings().is_production:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")

    path = request.url.path
    if path.startswith("/assets/"):
        response.headers.setdefault("Cache-Control", "public, max-age=31536000, immutable")
    elif path.startswith(("/legacy3d/", "/vendor/", "/maps/")):
        response.headers["Cache-Control"] = "no-cache, must-revalidate"
    elif path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    elif "text/html" in response.headers.get("content-type", "") or path == "/":
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"

    return response


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(_request: Request, exc: SQLAlchemyError):
    logger.error("Unhandled database error (%s)", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "A database operation failed. Please try again later."},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    logger.error("Unhandled server error (%s)", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal server error occurred."},
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth_router.router)
app.include_router(campus_router.router)
app.include_router(navigation_router.router)
app.include_router(chatbot_router.router)
app.include_router(user_router.router)
app.include_router(admin_router.router)


@app.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.error("Health check database failure (%s)", type(exc).__name__)
        return JSONResponse(
            status_code=503,
            content={"status": "degraded", "database": "unavailable", "version": "2.0.0"},
        )
    active_settings = get_settings()
    return {
        "status": "ok",
        "database": "ok",
        "app": active_settings.APP_NAME,
        "environment": active_settings.APP_ENV,
        "version": "2.0.0",
    }


# Optional production SPA static serving when frontend/dist exists
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if FRONTEND_DIST.exists():
    dist_root = FRONTEND_DIST.resolve()
    for subdir in ("assets", "maps", "legacy3d", "vendor"):
        target_dir = dist_root / subdir
        if target_dir.exists():
            app.mount(f"/{subdir}", StaticFiles(directory=str(target_dir)), name=subdir)

    @app.api_route("/{full_path:path}", methods=["GET", "HEAD"])
    def serve_spa(full_path: str):
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found")
        candidate = (dist_root / full_path).resolve()
        if full_path and candidate.is_relative_to(dist_root) and candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(dist_root / "index.html"))
