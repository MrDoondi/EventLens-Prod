"""Add Google Drive OAuth fields on organizations.

Revision ID: 0005_google_drive
Revises: 0004_photo_web_watermark
Create Date: 2026-09-11
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005_google_drive"
down_revision: Union[str, None] = "0004_photo_web_watermark"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "organizations",
        sa.Column("google_refresh_token_enc", sa.Text(), nullable=True),
    )
    op.add_column(
        "organizations",
        sa.Column("google_account_email", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "organizations",
        sa.Column("google_connected_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("organizations", "google_connected_at")
    op.drop_column("organizations", "google_account_email")
    op.drop_column("organizations", "google_refresh_token_enc")
