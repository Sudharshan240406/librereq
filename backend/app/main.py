import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import STATIC_DIR
from app.db.session import init_db
from app.routers.extract import router as extract_router
from app.routers.process import router as process_router
from app.routers.download import router as download_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("librereq")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize SQLite database tables
    init_db()
    logger.info("Database tables initialized successfully.")
    yield


app = FastAPI(
    title="LibreReq - Intelligent Book Requirement Management System",
    description="Phase 2: Syllabus Extraction, Books Indent Template Engine, Excel/PDF Generation & SQLite Storage",
    version="2.0.0",
    lifespan=lifespan
)


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint to verify server readiness."""
    return {"status": "ok"}


# UI Endpoints
@app.get("/", tags=["UI"], summary="LibreReq Web Application")
async def serve_index():
    """Serves the main LibreReq UI for syllabus upload and indent generation."""
    index_file = STATIC_DIR / "index.html"
    return FileResponse(str(index_file))


@app.get("/result", tags=["UI"], summary="LibreReq Result Page")
async def serve_result():
    """Serves the LibreReq result page."""
    index_file = STATIC_DIR / "index.html"
    return FileResponse(str(index_file))


# Mount static directory
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# Include API routers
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
