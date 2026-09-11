"""Add face indexing observability columns to photos.

Revision ID: 0002_photo_face_obs
Revises: 0001_initial
Create Date: 2026-09-10
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_photo_face_obs"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("photos", sa.Column("face_count", sa.Integer(), nullable=True))
    op.add_column(
        "photos",
        sa.Column("faces_indexed_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("photos", "faces_indexed_at")
    op.drop_column("photos", "face_count")
