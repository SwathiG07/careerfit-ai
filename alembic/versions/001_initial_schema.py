"""Initial schema — candidates, resumes, analyses with pgvector

Revision ID: 001
Revises:
Create Date: 2025-01-01 00:00:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

# revision identifiers
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Get dialect name to conditionally execute database-specific statements
    bind = op.get_bind()
    is_sqlite = bind.dialect.name == "sqlite"

    # ── Enable pgvector extension ─────────────────────────────
    if not is_sqlite:
        op.execute("CREATE EXTENSION IF NOT EXISTS vector;")

    # ── candidates ────────────────────────────────────────────
    op.create_table(
        "candidates",
        sa.Column("id", sa.UUID(), nullable=False, server_default=sa.text("gen_random_uuid()") if not is_sqlite else None),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("phone", sa.String(50), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_candidates"),
        sa.UniqueConstraint("email", name="uq_candidates_email"),
    )
    op.create_index("ix_candidates_email", "candidates", ["email"])
    op.create_index("ix_candidates_full_name", "candidates", ["full_name"])

    # ── resumes ───────────────────────────────────────────────
    op.create_table(
        "resumes",
        sa.Column("id", sa.UUID(), nullable=False, server_default=sa.text("gen_random_uuid()") if not is_sqlite else None),
        sa.Column("candidate_id", sa.UUID(), nullable=False),
        sa.Column("file_name", sa.String(500), nullable=False),
        sa.Column("file_path", sa.String(1000), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("parsed_data", sa.JSON(), nullable=True),
        sa.Column("embedding", Vector(384) if not is_sqlite else sa.JSON(), nullable=True),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["candidate_id"], ["candidates.id"], name="fk_resumes_candidate_id_candidates", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_resumes"),
    )
    op.create_index("ix_resumes_candidate_id", "resumes", ["candidate_id"])

    # HNSW index for fast cosine similarity search on Postgres embeddings
    if not is_sqlite:
        op.execute("""
            CREATE INDEX ix_resumes_embedding_hnsw
            ON resumes USING hnsw (embedding vector_cosine_ops)
            WITH (m = 16, ef_construction = 64);
        """)

    # ── analyses ──────────────────────────────────────────────
    op.create_table(
        "analyses",
        sa.Column("id", sa.UUID(), nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("resume_id", sa.UUID(), nullable=False),
        sa.Column("candidate_id", sa.UUID(), nullable=False),
        sa.Column("job_description", sa.Text(), nullable=False),
        sa.Column("jd_embedding", Vector(384), nullable=True),
        sa.Column("similarity_score", sa.Float(), nullable=True),
        sa.Column("skill_gaps", sa.JSON(), nullable=True),
        sa.Column("learning_roadmap", sa.JSON(), nullable=True),
        sa.Column("matched_skills", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["resume_id"], ["resumes.id"], name="fk_analyses_resume_id_resumes", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["candidate_id"], ["candidates.id"], name="fk_analyses_candidate_id_candidates", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_analyses"),
    )
    op.create_index("ix_analyses_resume_id", "analyses", ["resume_id"])
    op.create_index("ix_analyses_candidate_id", "analyses", ["candidate_id"])
    op.create_index("ix_analyses_status", "analyses", ["status"])


def downgrade() -> None:
    bind = op.get_bind()
    is_sqlite = bind.dialect.name == "sqlite"

    op.drop_table("analyses")
    op.drop_table("resumes")
    op.drop_table("candidates")
    if not is_sqlite:
        op.execute("DROP EXTENSION IF EXISTS vector;")
