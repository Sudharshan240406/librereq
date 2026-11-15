import asyncio
import logging
import time
from pathlib import Path
from typing import Optional
from app.config import STORAGE_DIR

logger = logging.getLogger(__name__)

# 24 hours retention period in seconds
RETENTION_SECONDS = 24 * 3600


def cleanup_old_files(storage_dir: Optional[Path] = None, max_age_seconds: int = RETENTION_SECONDS) -> int:
    """
    Deletes files in storage_dir that were modified more than max_age_seconds ago.
    Protects database files (librereq.db) and subdirectories from accidental removal.
    Returns the count of deleted files.
    """
    target_dir = storage_dir or STORAGE_DIR
    if not target_dir.exists():
        return 0

    now = time.time()
    cutoff_time = now - max_age_seconds
    deleted_count = 0
    reclaimed_bytes = 0

    try:
        for file_path in target_dir.iterdir():
            # Skip directories (like check/ or others)
            if file_path.is_dir():
                continue

            # Protect SQLite database files
            if file_path.name.startswith("librereq.db"):
                continue

            try:
                stat = file_path.stat()
                if stat.st_mtime < cutoff_time:
                    file_size = stat.st_size
                    file_path.unlink(missing_ok=True)
                    deleted_count += 1
                    reclaimed_bytes += file_size
                    logger.info("Cleaned up expired file: %s (age %.1f hours)", file_path.name, (now - stat.st_mtime) / 3600)
            except Exception as err:
                logger.warning("Failed to evaluate/delete storage file %s: %s", file_path.name, err)

    except Exception as exc:
        logger.error("Error during storage cleanup scan in %s: %s", target_dir, exc)

    if deleted_count > 0:
        logger.info(
            "Storage cleanup complete: deleted %d file(s), reclaimed %.2f MB",
            deleted_count,
            reclaimed_bytes / (1024 * 1024)
        )
    return deleted_count


async def run_periodic_cleanup(interval_seconds: int = 3600):
    """
    Background worker that runs cleanup_old_files at startup and repeatedly every interval_seconds.
    """
    logger.info("Periodic storage cleanup task started (interval: %ds).", interval_seconds)
    while True:
        try:
            cleanup_old_files()
        except asyncio.CancelledError:
            logger.info("Periodic storage cleanup task cancelled.")
            break
        except Exception as exc:
            logger.warning("Unexpected error during periodic cleanup: %s", exc)

        try:
            await asyncio.sleep(interval_seconds)
        except asyncio.CancelledError:
            logger.info("Periodic storage cleanup sleep cancelled.")
            break
