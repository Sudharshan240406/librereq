import os
from pathlib import Path
from typing import Optional

# LibreReq Phase 1 & 2 Configuration Settings

# Default class strength for KSIT VTU courses
CLASS_STRENGTH: int = int(os.getenv("CLASS_STRENGTH", "180"))

# Maximum upload file size in megabytes
MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "20"))
MAX_UPLOAD_BYTES: int = MAX_UPLOAD_MB * 1024 * 1024

# Copies requested defaults (None => leave cell empty)
COPIES_TEXT: Optional[int] = None
COPIES_REFERENCE: Optional[int] = None

# Default department
DEPARTMENT_NAME: str = os.getenv("DEPARTMENT_NAME", "Computer Science & Engineering")

# Storage directory for uploaded/generated files
BASE_DIR: Path = Path(__file__).resolve().parent.parent
STORAGE_DIR: Path = BASE_DIR / "storage"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

# Templates directory
TEMPLATE_DIR: Path = BASE_DIR / "templates"

# SQLite Database URL
DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{STORAGE_DIR / 'librereq.db'}")
