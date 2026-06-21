"""
CareerFit AI — Analysis Repository

Data access layer for Analysis operations.
Follows the Repository Pattern with async SQLAlchemy sessions.
"""

import uuid
import logging
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.analysis import Analysis
from app.core.constants import AnalysisStatus

logger = logging.getLogger(__name__)


class AnalysisRepository:
    """
    Repository for Analysis CRUD operations.

    Handles analysis result persistence and retrieval.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        resume_id: uuid.UUID,
        candidate_id: uuid.UUID,
        job_description: str,
        analysis_mode: str = "job_description",
        status: str = AnalysisStatus.PENDING,
    ) -> Analysis:
        """
        Create a new analysis record with initial PENDING status.

        Args:
            resume_id: FK to the resume being analyzed.
            candidate_id: FK to the candidate (denormalized).
            job_description: The JD text.
            analysis_mode: 'job_description' or 'career_goal'.
            status: Initial status (default: PENDING).

        Returns:
            The newly created Analysis ORM object.
        """
        analysis = Analysis(
            resume_id=resume_id,
            candidate_id=candidate_id,
            job_description=job_description,
            analysis_mode=analysis_mode,
            status=status,
        )
        self.db.add(analysis)
        await self.db.flush()
        await self.db.refresh(analysis)
        logger.info(
            "Created analysis %s for resume %s", analysis.id, resume_id
        )
        return analysis

    async def get_by_id(self, analysis_id: uuid.UUID) -> Analysis | None:
        """
        Retrieve an analysis by its UUID.

        Args:
            analysis_id: The analysis's unique identifier.

        Returns:
            Analysis if found, None otherwise.
        """
        stmt = (
            select(Analysis)
            .options(
                selectinload(Analysis.resume),
                selectinload(Analysis.candidate),
            )
            .where(Analysis.id == analysis_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_candidate_id(
        self, candidate_id: uuid.UUID
    ) -> list[Analysis]:
        """
        Retrieve all analyses for a given candidate.

        Args:
            candidate_id: The candidate's UUID.

        Returns:
            List of Analysis objects ordered by creation date (newest first).
        """
        stmt = (
            select(Analysis)
            .options(selectinload(Analysis.resume))
            .where(Analysis.candidate_id == candidate_id)
            .order_by(Analysis.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def update_results(
        self,
        analysis_id: uuid.UUID,
        *,
        similarity_score: float | None = None,
        match_breakdown: dict | None = None,
        skill_gaps: list[dict] | None = None,
        learning_roadmap: dict | None = None,
        matched_skills: list[str] | None = None,
        jd_embedding: list[float] | None = None,
        status: str = AnalysisStatus.COMPLETED,
    ) -> Analysis | None:
        """
        Update an analysis with computed results.

        Args:
            analysis_id: The analysis UUID.
            similarity_score: Cosine similarity (0–100).
            match_breakdown: Breakdown of match scores.
            skill_gaps: List of skill gap dicts.
            learning_roadmap: 90-day learning plan dict.
            matched_skills: List of matched skill names.
            jd_embedding: Job description embedding vector.
            status: New status (default: COMPLETED).

        Returns:
            Updated Analysis, or None if not found.
        """
        analysis = await self.get_by_id(analysis_id)
        if analysis is None:
            return None

        if similarity_score is not None:
            analysis.similarity_score = similarity_score
        if match_breakdown is not None:
            analysis.match_breakdown = match_breakdown
        if skill_gaps is not None:
            analysis.skill_gaps = skill_gaps
        if learning_roadmap is not None:
            analysis.learning_roadmap = learning_roadmap
        if matched_skills is not None:
            analysis.matched_skills = matched_skills
        if jd_embedding is not None:
            analysis.jd_embedding = jd_embedding
        analysis.status = status

        await self.db.flush()
        await self.db.refresh(analysis)
        logger.info(
            "Updated analysis %s — status=%s, score=%s",
            analysis_id,
            status,
            similarity_score,
        )
        return analysis

    async def update_status(
        self, analysis_id: uuid.UUID, status: str
    ) -> Analysis | None:
        """
        Update only the status of an analysis.

        Args:
            analysis_id: The analysis UUID.
            status: New status value.

        Returns:
            Updated Analysis, or None if not found.
        """
        analysis = await self.get_by_id(analysis_id)
        if analysis is None:
            return None
        analysis.status = status
        await self.db.flush()
        await self.db.refresh(analysis)
        return analysis

    async def list_all(self) -> list[Analysis]:
        """
        List all analyses, newest first.

        Returns:
            List of all Analysis objects with related data loaded.
        """
        stmt = (
            select(Analysis)
            .options(
                selectinload(Analysis.resume),
                selectinload(Analysis.candidate),
            )
            .order_by(Analysis.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
