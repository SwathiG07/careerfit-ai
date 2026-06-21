"""
CareerFit AI — Resume SQLAlchemy Model

Represents an uploaded resume with extracted text and embedding.
"""

import uuid
from datetime import datetime

from sqlalchemy import String, Text, ForeignKey, DateTime, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.core.constants import EMBEDDING_DIMENSION
from app.db.types import EmbeddingVector


class Resume(Base):
    """
    A parsed resume document with its vector embedding.

    Attributes:
        id: Unique identifier (UUID).
        candidate_id: FK to the owning candidate.
        file_name: Original uploaded file name.
        file_path: Server-side storage path.
        raw_text: Full extracted text from the PDF.
        parsed_data: Structured JSON from intelligent parsing
                     (skills, experience, education, etc.).
        embedding: 384-dim vector from SentenceTransformers.
        uploaded_at: Timestamp of upload.
    """

    __tablename__ = "resumes"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    file_name: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )
    file_path: Mapped[str] = mapped_column(
        String(1000),
        nullable=False,
    )
    raw_text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
    )
    parsed_data: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )
    embedding = mapped_column(
        EmbeddingVector(EMBEDDING_DIMENSION),
        nullable=True,
    )
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # ── Relationships ─────────────────────────────────────────
    candidate: Mapped["Candidate"] = relationship(  # noqa: F821
        back_populates="resumes",
    )
    analyses: Mapped[list["Analysis"]] = relationship(  # noqa: F821
        back_populates="resume",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Resume(id={self.id}, file='{self.file_name}')>"
