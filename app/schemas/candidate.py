"""
CareerFit AI — Candidate Pydantic Schemas

Request/response schemas for candidate endpoints.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CandidateCreate(BaseModel):
    """Schema for creating a new candidate (part of resume upload)."""

    full_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Candidate's full name.",
        examples=["Jane Doe"],
    )
    email: str = Field(
        ...,
        min_length=5,
        max_length=255,
        description="Candidate's email address (must be unique).",
        examples=["jane.doe@example.com"],
    )
    phone: str | None = Field(
        default=None,
        max_length=50,
        description="Candidate's phone number.",
        examples=["+1-555-123-4567"],
    )


class CandidateResponse(BaseModel):
    """Schema for candidate data in API responses."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: str
    phone: str | None = None
    created_at: datetime
    updated_at: datetime | None = None
