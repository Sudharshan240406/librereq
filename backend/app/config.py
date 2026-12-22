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
COPIES_TEXT: Optional[int] = int(os.getenv("COPIES_TEXT")) if os.getenv("COPIES_TEXT") else None
COPIES_REFERENCE: Optional[int] = int(os.getenv("COPIES_REFERENCE")) if os.getenv("COPIES_REFERENCE") else None

# Default department
DEPARTMENT_NAME: str = os.getenv("DEPARTMENT_NAME", "Computer Science & Engineering")

# Base directory
BASE_DIR: Path = Path(__file__).resolve().parent.parent

# Storage directory for uploaded/generated files (configurable via env var)
STORAGE_DIR: Path = Path(os.getenv("STORAGE_DIR", str(BASE_DIR / "storage")))
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

# Templates directory
TEMPLATE_DIR: Path = BASE_DIR / "templates"

# Frontend production build distribution directory
FRONTEND_DIST: Path = Path(os.getenv("FRONTEND_DIST", str(BASE_DIR.parent / "frontend" / "dist")))

# Static directory for web UI
STATIC_DIR: Path = Path(__file__).resolve().parent / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)

# Assets directory for optional logo, icons
ASSETS_DIR: Path = BASE_DIR / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)
LOGO_PATH: Path = ASSETS_DIR / "ksit_logo.png"

# Watermark settings
WATERMARK_ENABLED_DEFAULT: bool = os.getenv("WATERMARK_ENABLED_DEFAULT", "true").lower() in ("true", "1", "yes")
WATERMARK_TEXT: str = os.getenv("WATERMARK_TEXT", "K.S. INSTITUTE OF TECHNOLOGY")

# SQLite Database URL
DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{STORAGE_DIR / 'librereq.db'}")

# CORS allowed origins (comma-separated, empty by default for same-origin mode)
def parse_allowed_origins(raw: str) -> list[str]:
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]

ALLOWED_ORIGINS: list[str] = parse_allowed_origins(os.getenv("ALLOWED_ORIGINS", ""))

# Disable Swagger/OpenAPI docs in production (ENV=production or DISABLE_DOCS=true)
DISABLE_DOCS: bool = (
    os.getenv("DISABLE_DOCS", "").lower() in ("true", "1", "yes")
    or os.getenv("ENV", "").lower() == "production"
)

# Known publishers used to split title and publisher when a comma is missing
KNOWN_PUBLISHERS: list[str] = [
    "Lambert Academic Publishing",
    "Kluwer Academic Publishers",
    "Cambridge University Press",
    "Vayu Education of India",
    "Oxford University Press",
    "Sri Nandi Publications",
    "Vikas Publishing House",
    "Manning Publications",
    "Najekar Publications",
    "IT Revolution Press",
    "Dorling Kindersley",
    "Tata McGraw Hill",
    "Tata McGraw-Hill",
    "TataMcGraw-Hill",
    "McGraw Hill Education",
    "McGrawHill Education",
    "McGraw Hill",
    "McGraw-Hill",
    "McGrawHill",
    "Dover Publications",
    "Universities Press",
    "Morgan Kaufmann",
    "Morgan Kauffman",
    "Recursive Press",
    "Addison-Wesley",
    "Academic Press",
    "Prentice Hall",
    "Packt Publishing",
    "Oxford Press",
    "O'Reilly Media",
    "O’Reilly Media",
    "O'Reilly",
    "O’Reilly",
    "Oreilly",
    "MIT Press",
    "CRC Press",
    "SAP Press",
    "S Chand",
    "Springer",
    "Elsevier",
    "Cengage",
    "Thomson",
    "Pearson",
    "Khanna",
    "Narosa",
    "Apress",
    "Wiley",
    "Packt",
    "PHI",
]
