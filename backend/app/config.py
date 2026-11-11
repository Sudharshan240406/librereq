import os

# LibreReq Phase 1 Configuration Settings

# Default class strength for KSIT VTU courses
CLASS_STRENGTH: int = int(os.getenv("CLASS_STRENGTH", "180"))

# Maximum upload file size in megabytes
MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "20"))
MAX_UPLOAD_BYTES: int = MAX_UPLOAD_MB * 1024 * 1024
