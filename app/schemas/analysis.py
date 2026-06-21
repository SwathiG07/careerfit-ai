"""
CareerFit AI — Analysis Pydantic Schemas

Request/response schemas for analysis endpoints, including
skill gaps and learning roadmap sub-schemas.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ── Sub-schemas ────────────────────────────────────────────────

class SkillGap(BaseModel):
    """A single identified skill gap."""

    skill: str = Field(..., description="Name of the missing skill.")
    priority: str = Field(
        ...,
        description="Priority level: critical, high, medium, low.",
    )
    description: str = Field(
        default="",
        description="Why this skill matters for the role.",
    )
    resources: list | dict = Field(
        default_factory=list,
        description="Suggested free learning resources.",
    )


class RoadmapWeek(BaseModel):
    """A single week in the learning roadmap."""

    week: int = Field(..., ge=1, le=52, description="Week number (1–52).")
    focus: str = Field(..., description="Main focus area for the week.")
    tasks: list[str] = Field(
        default_factory=list,
        description="Specific learning tasks.",
    )
    resources: list | dict = Field(
        default_factory=list,
        description="Free learning resources (URLs, courses, docs).",
    )
    milestone: str = Field(
        default="",
        description="What should be accomplished by end of week.",
    )


class LearningRoadmap(BaseModel):
    """AI-generated 90-day learning plan."""

    title: str = Field(default="", description="Roadmap title.")
    summary: str = Field(default="", description="Overview of the learning plan.")
    duration_days: int = Field(default=90, description="Duration of roadmap in days.")
    weeks: list[RoadmapWeek] = Field(
        default_factory=list,
        description="Week-by-week breakdown.",
    )


# ── Request / Response ─────────────────────────────────────────

class AnalysisRequest(BaseModel):
    """Request body for creating a new analysis."""

    resume_id: uuid.UUID = Field(
        ...,
        description="UUID of the resume to analyze.",
    )
    job_description: str = Field(
        ...,
        min_length=3,
        max_length=10000,
        description="Full job description text or career goal.",
        examples=[
            "We are looking for a Senior Backend Engineer..."
        ],
    )
    analysis_mode: str = Field(
        default="job_description",
        description="Mode of analysis: 'job_description' or 'career_goal'.",
    )
    roadmap_duration: int = Field(
        default=90,
        description="Duration of the generated roadmap in days (30, 60, 90, 180).",
    )


class AnalysisResponse(BaseModel):
    """Full analysis result returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    resume_id: uuid.UUID
    candidate_id: uuid.UUID
    analysis_mode: str = "job_description"
    job_description: str
    similarity_score: float | None = None
    match_breakdown: dict | None = None
    skill_gaps: list[SkillGap] | None = None
    learning_roadmap: LearningRoadmap | None = None
    matched_skills: list[str] | None = None
    status: str
    created_at: datetime


class AnalysisSummary(BaseModel):
    """Lightweight analysis summary for list views."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    resume_id: uuid.UUID
    candidate_id: uuid.UUID
    analysis_mode: str = "job_description"
    similarity_score: float | None = None
    status: str
    created_at: datetime
