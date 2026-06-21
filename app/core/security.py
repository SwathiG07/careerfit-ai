"""
CareerFit AI — Security Utilities

CORS configuration and file upload validation.
"""

from fastapi import UploadFile, HTTPException, status

from app.core.constants import ALLOWED_FILE_TYPES, ALLOWED_EXTENSIONS, MAX_FILE_SIZE_MB


# ── CORS Configuration ────────────────────────────────────────
CORS_ORIGINS: list[str] = [
    "http://localhost:8501",   # Streamlit default
    "http://localhost:3000",   # Alternative frontend
    "http://frontend:8501",   # Docker service name
    "http://127.0.0.1:8501",
]

CORS_CONFIG: dict = {
    "allow_origins": CORS_ORIGINS,
    "allow_credentials": True,
    "allow_methods": ["*"],
    "allow_headers": ["*"],
}


# ── File Validation ───────────────────────────────────────────
async def validate_upload_file(file: UploadFile) -> None:
    """
    Validate an uploaded file for type and size.

    Args:
        file: The uploaded file to validate.

    Raises:
        HTTPException: If the file fails validation.
    """
    # Check file extension
    if file.filename:
        extension = "." + file.filename.rsplit(".", maxsplit=1)[-1].lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"File type '{extension}' not allowed. "
                    f"Accepted: {', '.join(ALLOWED_EXTENSIONS)}"
                ),
            )

    # Check MIME type
    if file.content_type and file.content_type not in ALLOWED_FILE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Content type '{file.content_type}' not allowed. "
                f"Accepted: {', '.join(ALLOWED_FILE_TYPES)}"
            ),
        )

    # Check file size (read and reset)
    contents = await file.read()
    max_bytes = MAX_FILE_SIZE_MB * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds {MAX_FILE_SIZE_MB}MB limit.",
        )
    # Reset file position so downstream consumers can read it
    await file.seek(0)
