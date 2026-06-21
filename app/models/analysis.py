"""
CareerFit AI — Analysis SQLAlchemy Model

Represents a resume-vs-job-description analysis result.
"""

import uuid
from datetime import datetime

from sqlalchemy import String, Text, Float, ForeignKey, DateTime, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.core.constants import EMBEDDING_DIMENSION, AnalysisStatus
from app.db.types import EmbeddingVector


class Analysis(Base):
    """
    A complete analysis comparing a resume against a job description.

    Stores the semantic similarity score, skill gap analysis,
    matched skills, and AI-generated learning roadmap.

    Attributes:
        id: Unique identifier (UUID).
        resume_id: FK to the analyzed resume.
        candidate_id: FK to the candidate (denormalized for fast lookup).
        analysis_mode: 'job_description' or 'career_goal'.
        job_description: The JD text used for comparison (or the career goal).
        jd_embedding: 384-dim vector of the job description.
        similarity_score: Cosine similarity as 0–100 percentage.
        match_breakdown: JSON detailing score breakdown (Skill, Project, Experience, Education).
        skill_gaps: JSON list of identified skill gaps.
        learning_roadmap: JSON 90-day learning plan.
        matched_skills: JSON list of skills that matched.
        status: Processing status (pending/processing/completed/failed).
        created_at: Timestamp of analysis creation.
    """

    __tablename__ = "analyses"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    resume_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    analysis_mode: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="job_description",
        server_default="job_description",
    )
    jd_embedding = mapped_column(
        EmbeddingVector(EMBEDDING_DIMENSION),
        nullable=True,
    )
    similarity_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    match_breakdown: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )
    skill_gaps: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )
    learning_roadmap: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )
    matched_skills: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=AnalysisStatus.PENDING,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # ── Relationships ─────────────────────────────────────────
    resume: Mapped["Resume"] = relationship(  # noqa: F821
        back_populates="analyses",
    )
    candidate: Mapped["Candidate"] = relationship(  # noqa: F821
        back_populates="analyses",
    )

    def __repr__(self) -> str:
        return (
            f"<Analysis(id={self.id}, score={self.similarity_score}, "
            f"status='{self.status}')>"
        )
