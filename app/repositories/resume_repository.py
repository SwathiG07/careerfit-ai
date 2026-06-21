"""
CareerFit AI — Resume Repository

Data access layer for Resume operations.
Follows the Repository Pattern with async SQLAlchemy sessions.
"""

import uuid
import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.resume import Resume

logger = logging.getLogger(__name__)


class ResumeRepository:
    """
    Repository for Resume CRUD operations.

    Handles resume persistence including vector embeddings.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        candidate_id: uuid.UUID,
        file_name: str,
        file_path: str,
        raw_text: str,
        parsed_data: dict | None = None,
        embedding: list[float] | None = None,
    ) -> Resume:
        """
        Create a new resume record.

        Args:
            candidate_id: FK to the owning candidate.
            file_name: Original file name.
            file_path: Server-side storage path.
            raw_text: Extracted text from the PDF.
            parsed_data: Structured data from intelligent parsing.
            embedding: 384-dim embedding vector.

        Returns:
            The newly created Resume ORM object.
        """
        resume = Resume(
            candidate_id=candidate_id,
            file_name=file_name,
            file_path=file_path,
            raw_text=raw_text,
            parsed_data=parsed_data,
            embedding=embedding,
        )
        self.db.add(resume)
        await self.db.flush()
        await self.db.refresh(resume)
        logger.info("Created resume: %s for candidate %s", file_name, candidate_id)
        return resume

    async def get_by_id(self, resume_id: uuid.UUID) -> Resume | None:
        """
        Retrieve a resume by its UUID, with candidate eagerly loaded.

        Args:
            resume_id: The resume's unique identifier.

        Returns:
            Resume if found, None otherwise.
        """
        stmt = (
            select(Resume)
            .options(selectinload(Resume.candidate))
            .where(Resume.id == resume_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_candidate_id(
        self, candidate_id: uuid.UUID
    ) -> list[Resume]:
        """
        Retrieve all resumes for a given candidate.

        Args:
            candidate_id: The candidate's UUID.

        Returns:
            List of Resume objects ordered by upload date (newest first).
        """
        stmt = (
            select(Resume)
            .where(Resume.candidate_id == candidate_id)
            .order_by(Resume.uploaded_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def update_embedding(
        self, resume_id: uuid.UUID, embedding: list[float]
    ) -> Resume | None:
        """
        Update the embedding vector for a resume.

        Args:
            resume_id: The resume's UUID.
            embedding: New embedding vector.

        Returns:
            Updated Resume, or None if not found.
        """
        resume = await self.get_by_id(resume_id)
        if resume is None:
            return None
        resume.embedding = embedding
        await self.db.flush()
        await self.db.refresh(resume)
        logger.info("Updated embedding for resume: %s", resume_id)
        return resume

    async def list_all(self) -> list[Resume]:
        """
        List all resumes with candidates, newest first.

        Returns:
            List of all Resume objects.
        """
        stmt = (
            select(Resume)
            .options(selectinload(Resume.candidate))
            .order_by(Resume.uploaded_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
