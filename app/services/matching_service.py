"""
CareerFit AI — Semantic Matching Service

Computes cosine similarity between resume and job description
embeddings to produce a 0–100 match score.
"""

import logging
import math
from typing import Optional

from app.core.constants import (
    SIMILARITY_EXCELLENT,
    SIMILARITY_GOOD,
    SIMILARITY_FAIR,
    SIMILARITY_LABELS,
)

logger = logging.getLogger(__name__)


class MatchingService:
    """
    Service for semantic similarity computation.

    Uses cosine similarity on pre-normalized embedding vectors
    (produced by EmbeddingService with normalize_embeddings=True).
    For normalized vectors, cosine similarity = dot product.
    """

    @staticmethod
    def cosine_similarity(
        vec_a: list[float], vec_b: list[float]
    ) -> float:
        """
        Compute cosine similarity between two vectors.

        Since SentenceTransformers returns unit-norm vectors,
        cosine similarity reduces to the dot product.

        Args:
            vec_a: First embedding vector.
            vec_b: Second embedding vector.

        Returns:
            Cosine similarity in range [-1, 1].
        """
        if len(vec_a) != len(vec_b):
            raise ValueError(
                f"Vector dimension mismatch: {len(vec_a)} vs {len(vec_b)}"
            )

        dot = sum(a * b for a, b in zip(vec_a, vec_b))

        # Compute magnitudes for general safety (handles non-normalized vectors)
        mag_a = math.sqrt(sum(a * a for a in vec_a))
        mag_b = math.sqrt(sum(b * b for b in vec_b))

        if mag_a == 0 or mag_b == 0:
            logger.warning("Zero-magnitude vector encountered in cosine similarity.")
            return 0.0

        return dot / (mag_a * mag_b)

    def calculate_similarity_score(
        self,
        resume_embedding: list[float],
        jd_embedding: list[float],
    ) -> float:
        """
        Calculate a 0–100 similarity score between a resume and JD.

        Args:
            resume_embedding: Resume's 384-dim embedding vector.
            jd_embedding: Job description's 384-dim embedding vector.

        Returns:
            Percentage score in range [0.0, 100.0].
        """
        raw = self.cosine_similarity(resume_embedding, jd_embedding)
        # Cosine similarity ranges [-1, 1]; clamp and scale to [0, 100]
        clamped = max(0.0, min(1.0, raw))
        score = round(clamped * 100, 2)
        logger.info("Similarity score: %.2f%% (raw cosine: %.4f)", score, raw)
        return score

    @staticmethod
    def get_match_label(score: float) -> str:
        """
        Get a human-readable label for a similarity score.

        Args:
            score: Score in range [0, 100].

        Returns:
            Label string (e.g., "Excellent Match", "Good Match").
        """
        for label, (low, high) in SIMILARITY_LABELS.items():
            if low <= score <= high:
                return label
        return "Poor Match"

    @staticmethod
    def extract_matched_skills(
        resume_skills: list[str],
        jd_text: str,
    ) -> list[str]:
        """
        Find which resume skills appear in the job description.

        Case-insensitive keyword matching for fast, free skill matching.

        Args:
            resume_skills: List of skills extracted from the resume.
            jd_text: Raw job description text.

        Returns:
            List of skills that appear in the JD.
        """
        jd_lower = jd_text.lower()
        matched = [
            skill for skill in resume_skills
            if skill.lower() in jd_lower
        ]
        logger.info(
            "Matched %d/%d skills against JD.", len(matched), len(resume_skills)
        )
        return matched
