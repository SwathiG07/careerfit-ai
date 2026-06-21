"""
Tests for semantic matching and embedding services.
"""

import math
import pytest
from unittest.mock import MagicMock, AsyncMock, patch

from app.services.matching_service import MatchingService


# ── Matching Service Tests ────────────────────────────────────

class TestMatchingService:
    def setup_method(self):
        self.service = MatchingService()

    def test_cosine_similarity_identical_vectors(self):
        """Identical vectors should have similarity of 1.0."""
        vec = [1.0, 0.0, 0.0]
        score = self.service.cosine_similarity(vec, vec)
        assert abs(score - 1.0) < 1e-9

    def test_cosine_similarity_orthogonal_vectors(self):
        """Orthogonal vectors should have similarity of 0.0."""
        vec_a = [1.0, 0.0, 0.0]
        vec_b = [0.0, 1.0, 0.0]
        score = self.service.cosine_similarity(vec_a, vec_b)
        assert abs(score) < 1e-9

    def test_cosine_similarity_opposite_vectors(self):
        """Opposite vectors should have similarity of -1.0."""
        vec_a = [1.0, 0.0]
        vec_b = [-1.0, 0.0]
        score = self.service.cosine_similarity(vec_a, vec_b)
        assert abs(score - (-1.0)) < 1e-9

    def test_cosine_similarity_dimension_mismatch_raises(self):
        """Mismatched vector dimensions should raise ValueError."""
        with pytest.raises(ValueError, match="dimension mismatch"):
            self.service.cosine_similarity([1.0, 2.0], [1.0, 2.0, 3.0])

    def test_calculate_similarity_score_returns_0_100(self):
        """Score should always be in [0, 100] range."""
        vec_a = [1.0] + [0.0] * 383
        vec_b = [0.8] + [0.0] * 383
        score = self.service.calculate_similarity_score(vec_a, vec_b)
        assert 0.0 <= score <= 100.0

    def test_calculate_similarity_score_high_for_similar(self):
        """Very similar vectors should yield a high score."""
        vec = [0.1] * 384
        import math
        mag = math.sqrt(sum(x * x for x in vec))
        norm_vec = [x / mag for x in vec]
        score = self.service.calculate_similarity_score(norm_vec, norm_vec)
        assert score > 90.0

    def test_calculate_similarity_score_zero_for_negative_cosine(self):
        """Negative cosine similarity should be clamped to 0."""
        vec_a = [1.0, 0.0]
        vec_b = [-1.0, 0.0]
        score = self.service.calculate_similarity_score(vec_a, vec_b)
        assert score == 0.0

    def test_get_match_label_excellent(self):
        assert MatchingService.get_match_label(85) == "Excellent Match"

    def test_get_match_label_good(self):
        assert MatchingService.get_match_label(65) == "Good Match"

    def test_get_match_label_fair(self):
        assert MatchingService.get_match_label(50) == "Fair Match"

    def test_get_match_label_poor(self):
        assert MatchingService.get_match_label(20) == "Poor Match"

    def test_extract_matched_skills_finds_matching(self):
        resume_skills = ["Python", "FastAPI", "Docker", "Rust"]
        jd = "We need Python developers with FastAPI experience."
        matched = MatchingService.extract_matched_skills(resume_skills, jd)
        assert "Python" in matched
        assert "FastAPI" in matched
        assert "Rust" not in matched  # Not in JD

    def test_extract_matched_skills_case_insensitive(self):
        resume_skills = ["PYTHON", "docker"]
        jd = "Experience with python and Docker required."
        matched = MatchingService.extract_matched_skills(resume_skills, jd)
        assert len(matched) == 2

    def test_extract_matched_skills_empty_resume(self):
        assert MatchingService.extract_matched_skills([], "Any JD text") == []


# ── Embedding Service Tests ───────────────────────────────────

class TestEmbeddingService:
    @pytest.mark.asyncio
    async def test_generate_embedding_returns_list_of_floats(self):
        """Embedding should return a list of 384 floats."""
        with patch("app.services.embedding_service._load_model_sync") as mock_load:
            mock_model = MagicMock()
            import numpy as np
            mock_model.encode = MagicMock(return_value=np.array([0.1] * 384))
            mock_model.get_sentence_embedding_dimension = MagicMock(return_value=384)
            mock_load.return_value = mock_model

            from app.services.embedding_service import EmbeddingService
            svc = EmbeddingService()
            result = await svc.generate_embedding("Test text for embedding")

        assert isinstance(result, list)
        assert len(result) == 384
        assert all(isinstance(x, float) for x in result)

    @pytest.mark.asyncio
    async def test_generate_embedding_raises_on_empty_text(self):
        """Empty text should raise ValueError."""
        with patch("app.services.embedding_service._load_model_sync") as mock_load:
            mock_model = MagicMock()
            mock_model.get_sentence_embedding_dimension = MagicMock(return_value=384)
            mock_load.return_value = mock_model

            from app.services.embedding_service import EmbeddingService
            svc = EmbeddingService()

        with pytest.raises(ValueError, match="empty text"):
            await svc.generate_embedding("")

    @pytest.mark.asyncio
    async def test_generate_embeddings_batch_empty_input(self):
        """Batch embedding with empty list should return empty list."""
        with patch("app.services.embedding_service._load_model_sync") as mock_load:
            mock_model = MagicMock()
            mock_model.get_sentence_embedding_dimension = MagicMock(return_value=384)
            mock_load.return_value = mock_model

            from app.services.embedding_service import EmbeddingService
            svc = EmbeddingService()

        result = await svc.generate_embeddings_batch([])
        assert result == []
