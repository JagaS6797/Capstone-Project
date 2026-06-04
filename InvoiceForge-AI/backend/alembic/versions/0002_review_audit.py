"""add review audit fields to if_documents

Revision ID: 0002_review_audit
Revises: 0001_init
Create Date: 2026-06-04
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002_review_audit"
down_revision = "0001_init"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "if_documents",
        sa.Column("review_reason", sa.Text(), nullable=True),
    )
    op.add_column(
        "if_documents",
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("if_documents", "reviewed_at")
    op.drop_column("if_documents", "review_reason")
