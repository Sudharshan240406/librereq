import asyncio
import logging
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import STATIC_DIR, FRONTEND_DIST, TEMPLATE_DIR, ALLOWED_ORIGINS, DISABLE_DOCS
from app.db.session import init_db
from app.routers.extract import router as extract_router
from app.routers.process import router as process_router
from app.routers.download import router as download_router
from app.services.cleanup import cleanup_old_files, run_periodic_cleanup
from app.services.pdf_generator import is_libreoffice_available

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("librereq")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. Initialize SQLite database tables
    init_db()
    logger.info("Database tables initialized successfully.")

    # 2. Run initial storage cleanup of files older than 24h
    deleted = cleanup_old_files()
    if deleted > 0:
        logger.info("Startup cleanup removed %d expired storage file(s).", deleted)

    # 3. Start background periodic cleanup (every 1 hour)
    cleanup_task = asyncio.create_task(run_periodic_cleanup(interval_seconds=3600))
    yield

    # Clean shutdown of background tasks
    cleanup_task.cancel()
    try:
        await cleanup_task
    except asyncio.CancelledError:
        pass
    logger.info("Server shutdown complete.")


app = FastAPI(
    title="LibreReq - Intelligent Book Requirement Management System",
    description="Intelligent VTU Syllabus Extraction, KSIT Books Indent Template Engine, Excel/PDF Generation & React UI",
    version="3.0.0",
    lifespan=lifespan,
    docs_url=None if DISABLE_DOCS else "/docs",
    redoc_url=None if DISABLE_DOCS else "/redoc",
    openapi_url=None if DISABLE_DOCS else "/openapi.json",
)


def configure_cors(target_app: FastAPI, origins: list[str]) -> None:
    """Enable CORS only for the explicitly configured origins."""
    if origins:
        target_app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["*"],
            expose_headers=["Content-Disposition"],
        )


configure_cors(app, ALLOWED_ORIGINS)


# Request Logging Middleware: logs id, method, path, content-length, status, and duration without file contents
@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    req_id = str(uuid.uuid4())[:8]
    start_time = time.perf_counter()
    content_len = request.headers.get("content-length", "0")

    try:
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start_time) * 1000
        # Don't log spammy health checks or docs assets if status is 200
        if request.url.path not in ("/health", "/favicon.ico"):
            logger.info(
                "[%s] %s %s | status=%d duration=%.1fms content_len=%s",
                req_id,
                request.method,
                request.url.path,
                response.status_code,
                duration_ms,
                content_len
            )
        return response
    except Exception as exc:
        duration_ms = (time.perf_counter() - start_time) * 1000
        logger.exception(
            "[%s] %s %s | UNHANDLED ERROR: %s duration=%.1fms",
            req_id,
            request.method,
            request.url.path,
            exc,
            duration_ms
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error_code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred during processing"
            }
        )


@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint reporting readiness, LibreOffice availability, and templates list.
    Contract: {"status": "ok", "libreoffice": bool, "templates": list}
    """
    templates = []
    if TEMPLATE_DIR.exists():
        templates = sorted([f.name for f in TEMPLATE_DIR.glob("*.json")])

    return {
        "status": "ok",
        "libreoffice": is_libreoffice_available(),
        "templates": templates
    }


# Include API routers (priority routing before static files)
app.include_router(extract_router)
app.include_router(process_router)
app.include_router(download_router)


# Global Exception Handlers to guarantee error contract {"error_code", "message"}
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    if isinstance(exc.detail, dict) and "error_code" in exc.detail:
        return JSONResponse(status_code=exc.status_code, content=exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error_code": f"HTTP_{exc.status_code}",
            "message": str(exc.detail)
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    msg = errors[0].get("msg", "Invalid request parameter") if errors else "Validation failed"
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error_code": "VALIDATION_ERROR",
            "message": f"Validation error: {msg}"
        }
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled server exception: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error_code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected error occurred during processing"
        }
    )


# Single-service Static & Frontend Assets Mounting:
# 1. Mount React built assets (/assets) if frontend/dist/assets exists
dist_assets = FRONTEND_DIST / "assets"
if dist_assets.exists():
    app.mount("/assets", StaticFiles(directory=str(dist_assets)), name="frontend_assets")

# 2. Mount backend static directory for fallback
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# 3. SPA Route handling for "/" and any client paths
@app.get("/{full_path:path}", tags=["Frontend"])
async def serve_frontend(full_path: str):
    """
    Serves frontend production build (frontend/dist/index.html) with fallback to backend/app/static/index.html.
    Prevents intercepting API or docs routes.
    """
    # API endpoints that do not exist must return 404 JSON, not HTML
    if full_path == "api" or full_path.startswith("api/"):
        raise StarletteHTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error_code": "NOT_FOUND", "message": f"API endpoint '/{full_path}' was not found"}
        )

    # Let FastAPI native docs/redoc/openapi pass through
    if full_path in ("docs", "redoc", "openapi.json"):
        raise StarletteHTTPException(status_code=status.HTTP_404_NOT_FOUND)

    # Check for direct file in frontend/dist (e.g. vite.svg, favicon.ico)
    if FRONTEND_DIST.exists():
        direct_file = FRONTEND_DIST / full_path
        if direct_file.is_file():
            return FileResponse(str(direct_file))

        index_file = FRONTEND_DIST / "index.html"
        if index_file.is_file():
            return FileResponse(str(index_file))

    # Fallback to backend static template
    fallback_index = STATIC_DIR / "index.html"
    if fallback_index.is_file():
        return FileResponse(str(fallback_index))

    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"error_code": "NOT_FOUND", "message": "Frontend build not found. Run 'npm run build' in frontend/."}
    )
