"""
CareerFit AI — File Helper Utilities

File upload saving, path management, and PDF validation.
"""

import os
import shutil
import logging
import uuid
import tempfile
from pathlib import Path

from fastapi import UploadFile

logger = logging.getLogger(__name__)


def _resolve_upload_base(base_dir: str = "uploads") -> Path:
    """
    Resolve the upload directory relative to the project root when needed.

    This keeps the API stable even if the process working directory changes
    (for example under tests or container entrypoints).
    """
    path = Path(base_dir)
    if not path.is_absolute():
        project_root = Path(__file__).resolve().parents[2]
        path = project_root / path
    return path


def get_upload_dir(base_dir: str = "uploads") -> Path:
    """
    Get (and create if needed) the upload directory.

    Args:
        base_dir: Base upload directory name.

    Returns:
        Resolved Path to the upload directory.
    """
    path = _resolve_upload_base(base_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


async def save_upload_file(file: UploadFile, upload_dir: str = "uploads") -> str:
    """
    Save an uploaded file to disk with a unique filename.

    Args:
        file: The FastAPI UploadFile object.
        upload_dir: Directory where files are saved.

    Returns:
        The absolute path string where the file was saved.
    """
    base = get_upload_dir(upload_dir)
    extension = Path(file.filename or "resume.pdf").suffix.lower()
    unique_name = f"{uuid.uuid4()}{extension}"
    dest_path = base / unique_name

    # Read content from upload and write to disk
    content = await file.read()
    try:
        with open(dest_path, "wb") as f:
            f.write(content)
    except PermissionError:
        fallback_base = Path(tempfile.gettempdir()) / "careerfit-ai" / "uploads"
        fallback_base.mkdir(parents=True, exist_ok=True)
        dest_path = fallback_base / unique_name
        with open(dest_path, "wb") as f:
            f.write(content)
        logger.warning("Upload fallback path used due to permission error: %s", dest_path)

    # Reset file pointer for any downstream consumers
    await file.seek(0)

    logger.info("Saved uploaded file → %s", dest_path)
    return str(dest_path)


def is_valid_pdf(file_path: str) -> bool:
    """
    Verify a file is a valid PDF by checking its magic bytes.

    Args:
        file_path: Path to the file to validate.

    Returns:
        True if the file starts with the PDF magic number (%PDF-).
    """
    try:
        with open(file_path, "rb") as f:
            header = f.read(5)
            return header == b"%PDF-"
    except OSError as e:
        logger.warning("Could not validate PDF at %s: %s", file_path, e)
        return False


def delete_file(file_path: str) -> bool:
    """
    Delete a file from disk.

    Args:
        file_path: Path to the file.

    Returns:
        True if deleted successfully, False otherwise.
    """
    try:
        Path(file_path).unlink(missing_ok=True)
        logger.info("Deleted file: %s", file_path)
        return True
    except OSError as e:
        logger.error("Failed to delete file %s: %s", file_path, e)
        return False


def get_file_size_mb(file_path: str) -> float:
    """
    Get file size in megabytes.

    Args:
        file_path: Path to the file.

    Returns:
        File size in MB, or 0.0 if not found.
    """
    try:
        size_bytes = os.path.getsize(file_path)
        return round(size_bytes / (1024 * 1024), 2)
    except OSError:
        return 0.0
