import os
from pathlib import Path
from fastapi import APIRouter, Depends, status
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.models import SyllabusModel, ExportModel
from app.schemas import ErrorResponse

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
    db: Session = Depends(get_db)
):
    """
    Downloads an exported artifact (.xlsx or .pdf) for a processed syllabus.
    Returns appropriate Content-Type and a user-friendly safe filename (e.g. Books_Indent_V_Sem.xlsx).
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

    clean_sem = syllabus.semester.replace(" ", "_").replace("/", "_")
    download_filename = f"Books_Indent_{clean_sem}_Sem.{fmt}"

    return FileResponse(
        path=export_record.path,
        media_type=MIME_TYPES[fmt],
        filename=download_filename
    )
