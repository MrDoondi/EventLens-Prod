"""Add optional guest portal expiry on galleries.

Revision ID: 0007_gallery_guest_expires
Revises: 0006_guest_otp_default_off
Create Date: 2026-09-11
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0007_gallery_guest_expires"
down_revision: Union[str, None] = "0006_guest_otp_default_off"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "galleries",
        sa.Column("guest_expires_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("galleries", "guest_expires_at")
