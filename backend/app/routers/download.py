import os
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session

from app.config import WATERMARK_ENABLED_DEFAULT
from app.db.session import get_db
from app.db.models import SyllabusModel, ExportModel
from app.schemas import ErrorResponse
from app.services.watermark import apply_watermark_to_pdf

router = APIRouter(prefix="/api", tags=["Downloads"])

MIME_TYPES = {
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "excel": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pdf": "application/pdf"
}


@router.get(
    "/download/{syllabus_id}/{file_format}",
    responses={
        200: {"description": "File download stream"},
        400: {"model": ErrorResponse, "description": "Invalid format requested"},
        404: {"model": ErrorResponse, "description": "File or syllabus not found"},
    },
    summary="Download generated Books Indent Excel or PDF file"
)
async def download_export(
    syllabus_id: str,
    file_format: str,
    watermark: Optional[bool] = Query(None, description="Whether to apply KSIT watermark to downloaded PDF (default from server settings)"),
    db: Session = Depends(get_db)
):
    """
    Downloads an exported artifact (.xlsx or .pdf) for a processed syllabus.
    Returns appropriate Content-Type and a user-friendly safe filename (e.g. Books_Indent_V_Sem.xlsx).

    For PDF:
    - If watermark is true (or omitted and default is true), applies a light grey diagonal
      watermark (and optional logo) behind the table content before serving.
    - If watermark is false, serves the clean, untouched PDF from storage.
    - Excel files are never watermarked.
    """
    fmt = file_format.lower()
    if fmt == "excel":
        fmt = "xlsx"
    if fmt not in MIME_TYPES:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "error_code": "INVALID_FORMAT",
                "message": f"Requested format '{file_format}' is invalid. Supported formats: xlsx, pdf"
            }
        )

    # Lookup syllabus and export records
    syllabus = db.query(SyllabusModel).filter(SyllabusModel.id == syllabus_id).first()
    if not syllabus:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={
                "error_code": "FILE_NOT_FOUND",
                "message": f"Syllabus with ID '{syllabus_id}' was not found"
            }
        )

    export_record = db.query(ExportModel).filter(
        ExportModel.syllabus_id == syllabus_id,
        ExportModel.format == fmt
    ).first()

    if not export_record or not os.path.exists(export_record.path):
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={
                "error_code": "FILE_NOT_FOUND",
                "message": f"Export file for syllabus '{syllabus_id}' in format '{fmt}' was not found on disk"
            }
        )

    import re
    clean_sem = re.sub(r'[\s,]+', '-', syllabus.semester.strip())
    download_filename = f"Books_Indent_{clean_sem}_Sem.{fmt}"

    file_to_serve = export_record.path

    if fmt == "pdf":
        apply_wm = WATERMARK_ENABLED_DEFAULT if watermark is None else watermark
        if apply_wm:
            clean_path = Path(export_record.path)
            cached_wm_path = clean_path.parent / f"{clean_path.stem}_watermarked.pdf"
            if not cached_wm_path.exists() or cached_wm_path.stat().st_mtime < clean_path.stat().st_mtime:
                apply_watermark_to_pdf(clean_path, cached_wm_path)
            file_to_serve = str(cached_wm_path)

    return FileResponse(
        path=file_to_serve,
        media_type=MIME_TYPES[fmt],
        filename=download_filename
    )
