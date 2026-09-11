"""Gallery guest phone OTP flag + verified guests table.

Revision ID: 0003_gallery_guest_otp
Revises: 0002_photo_face_obs
Create Date: 2026-09-11
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003_gallery_guest_otp"
down_revision: Union[str, None] = "0002_photo_face_obs"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "galleries",
        sa.Column(
            "require_guest_otp",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )
    op.create_table(
        "gallery_guests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "gallery_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("galleries.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("phone_e164", sa.String(length=20), nullable=False),
        sa.Column("notify_opt_in", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("gallery_id", "phone_e164", name="uq_gallery_guest_phone"),
    )


def downgrade() -> None:
    op.drop_table("gallery_guests")
    op.drop_column("galleries", "require_guest_otp")
