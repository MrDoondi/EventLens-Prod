"""Add web display derivative + gallery watermark toggle.

Revision ID: 0004_photo_web_watermark
Revises: 0003_gallery_guest_otp
Create Date: 2026-09-11
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004_photo_web_watermark"
down_revision: Union[str, None] = "0003_gallery_guest_otp"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("photos", sa.Column("web_key", sa.String(length=500), nullable=True))
    op.add_column(
        "galleries",
        sa.Column(
            "watermark_enabled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )


def downgrade() -> None:
    op.drop_column("galleries", "watermark_enabled")
    op.drop_column("photos", "web_key")
