"""
CareerFit AI — Application Constants

Centralized constants used across the application.
"""

from enum import StrEnum


# ── Embedding ──────────────────────────────────────────────────
EMBEDDING_DIMENSION: int = 384
"""Dimension of the all-MiniLM-L6-v2 sentence transformer model."""

MAX_EMBEDDING_TEXT_LENGTH: int = 5000
"""Maximum characters to embed (truncated to fit model token window)."""


# ── File Upload ────────────────────────────────────────────────
ALLOWED_FILE_TYPES: set[str] = {"application/pdf"}
"""MIME types allowed for resume upload."""

ALLOWED_EXTENSIONS: set[str] = {".pdf"}
"""File extensions allowed for resume upload."""

MAX_FILE_SIZE_MB: int = 10
"""Maximum upload file size in megabytes."""


# ── Analysis ───────────────────────────────────────────────────
class AnalysisStatus(StrEnum):
    """Status values for an analysis run."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


# ── Similarity Thresholds ─────────────────────────────────────
SIMILARITY_EXCELLENT: float = 80.0
SIMILARITY_GOOD: float = 60.0
SIMILARITY_FAIR: float = 40.0
SIMILARITY_POOR: float = 0.0

SIMILARITY_LABELS: dict[str, tuple[float, float]] = {
    "Excellent Match": (SIMILARITY_EXCELLENT, 100.0),
    "Good Match": (SIMILARITY_GOOD, SIMILARITY_EXCELLENT),
    "Fair Match": (SIMILARITY_FAIR, SIMILARITY_GOOD),
    "Poor Match": (SIMILARITY_POOR, SIMILARITY_FAIR),
}


# ── Skill Gap Priority ────────────────────────────────────────
class SkillPriority(StrEnum):
    """Priority levels for skill gaps."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


# ── Roadmap ────────────────────────────────────────────────────
ROADMAP_WEEKS: int = 12
"""Total weeks in the 90-day learning roadmap."""

ROADMAP_PHASES: list[dict[str, str | int]] = [
    {"name": "Foundation", "weeks": 4, "description": "Core skill building"},
    {"name": "Application", "weeks": 4, "description": "Hands-on projects"},
    {"name": "Mastery", "weeks": 4, "description": "Advanced topics & portfolio"},
]


# ── API ────────────────────────────────────────────────────────
API_V1_PREFIX: str = ""
"""API version prefix. Empty string means endpoints are at root."""

DEFAULT_PAGE_SIZE: int = 20
MAX_PAGE_SIZE: int = 100
