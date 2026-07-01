"""resume text, skill scores, integrity report

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-06-16 21:00:00.000000

"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b2c3d4e5f6a7"
down_revision: str | None = "a1b2c3d4e5f6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("candidates", schema=None) as batch_op:
        batch_op.add_column(sa.Column("resume_text", sa.Text(), nullable=True))

    with op.batch_alter_table("interviews", schema=None) as batch_op:
        batch_op.add_column(sa.Column("technical_score", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("soft_score", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("integrity_score", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("integrity_report", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("interviews", schema=None) as batch_op:
        batch_op.drop_column("integrity_report")
        batch_op.drop_column("integrity_score")
        batch_op.drop_column("soft_score")
        batch_op.drop_column("technical_score")

    with op.batch_alter_table("candidates", schema=None) as batch_op:
        batch_op.drop_column("resume_text")
