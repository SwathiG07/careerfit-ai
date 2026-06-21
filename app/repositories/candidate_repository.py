"""
CareerFit AI — Candidate Repository

Data access layer for Candidate operations.
Follows the Repository Pattern with async SQLAlchemy sessions.
"""

import uuid
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.candidate import Candidate
from app.schemas.candidate import CandidateCreate

logger = logging.getLogger(__name__)


class CandidateRepository:
    """
    Repository for Candidate CRUD operations.

    All methods accept an AsyncSession via dependency injection,
    keeping the repository stateless and testable.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, data: CandidateCreate) -> Candidate:
        """
        Create a new candidate record.

        Args:
            data: Validated candidate creation data.

        Returns:
            The newly created Candidate ORM object.
        """
        candidate = Candidate(
            full_name=data.full_name,
            email=data.email,
            phone=data.phone,
        )
        self.db.add(candidate)
        await self.db.flush()
        await self.db.refresh(candidate)
        logger.info("Created candidate: %s (%s)", candidate.full_name, candidate.email)
        return candidate

    async def get_by_id(self, candidate_id: uuid.UUID) -> Candidate | None:
        """
        Retrieve a candidate by their UUID.

        Args:
            candidate_id: The candidate's unique identifier.

        Returns:
            Candidate if found, None otherwise.
        """
        stmt = select(Candidate).where(Candidate.id == candidate_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Candidate | None:
        """
        Retrieve a candidate by their email address.

        Args:
            email: The candidate's email.

        Returns:
            Candidate if found, None otherwise.
        """
        stmt = select(Candidate).where(Candidate.email == email)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_or_create(self, data: CandidateCreate) -> tuple[Candidate, bool]:
        """
        Get an existing candidate by email or create a new one.

        Args:
            data: Candidate data (email used for lookup).

        Returns:
            Tuple of (Candidate, created: bool).
        """
        existing = await self.get_by_email(data.email)
        if existing:
            logger.info("Found existing candidate: %s", existing.email)
            return existing, False

        candidate = await self.create(data)
        return candidate, True

    async def list_all(self) -> list[Candidate]:
        """
        List all candidates ordered by creation date (newest first).

        Returns:
            List of all Candidate objects.
        """
        stmt = select(Candidate).order_by(Candidate.created_at.desc())
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
