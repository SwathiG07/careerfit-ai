"""
CareerFit AI — Resume Pydantic Schemas

Request/response schemas for resume upload endpoints.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.candidate import CandidateResponse


class ResumeResponse(BaseModel):
    """Schema for resume data in API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    candidate_id: uuid.UUID
    file_name: str
    raw_text: str = ""
    parsed_data: dict | None = None
    uploaded_at: datetime
    candidate: CandidateResponse | None = None


class ResumeUploadResponse(BaseModel):
    """Response returned after a successful resume upload."""

    message: str = Field(
        default="Resume uploaded and parsed successfully.",
        description="Status message.",
    )
    resume: ResumeResponse
