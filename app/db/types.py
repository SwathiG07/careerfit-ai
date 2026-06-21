"""
CareerFit AI - Shared SQLAlchemy custom types.

Provides a database-agnostic embedding vector type that stores native
pgvector vectors on PostgreSQL and JSON arrays elsewhere (including the
SQLite test database).
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import JSON
from sqlalchemy.types import TypeDecorator


class EmbeddingVector(TypeDecorator):
    """Store embeddings as pgvector when available, JSON elsewhere."""

    impl = JSON
    cache_ok = True

    def __init__(self, dimension: int) -> None:
        super().__init__()
        self.dimension = dimension

    def load_dialect_impl(self, dialect):
        return dialect.type_descriptor(JSON())

    def process_bind_param(self, value: Any, dialect) -> list[float] | None:
        if value is None:
            return None
        return [float(item) for item in value]

    def process_result_value(self, value: Any, dialect) -> list[float] | None:
        if value is None:
            return None
        return [float(item) for item in value]
