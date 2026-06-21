"""
CareerFit AI — Candidate SQLAlchemy Model

Represents a job candidate in the system.
"""

import uuid
from datetime import datetime

from sqlalchemy import String, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base, TimestampMixin


class Candidate(TimestampMixin, Base):
    """
    A job candidate who uploads resumes for analysis.

    Attributes:
        id: Unique identifier (UUID).
        full_name: Candidate's full name.
        email: Unique email address.
        phone: Optional phone number.
        resumes: Related Resume objects.
        analyses: Related Analysis objects.
    """

    __tablename__ = "candidates"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    full_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )
    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
        index=True,
    )
    phone: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    # ── Relationships ─────────────────────────────────────────
    resumes: Mapped[list["Resume"]] = relationship(  # noqa: F821
        back_populates="candidate",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    analyses: Mapped[list["Analysis"]] = relationship(  # noqa: F821
        back_populates="candidate",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Candidate(id={self.id}, name='{self.full_name}', email='{self.email}')>"
