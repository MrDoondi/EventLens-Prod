"""Default guest OTP off for v1 hosted demo (SMS deferred).

Revision ID: 0006_guest_otp_default_off
Revises: 0005_google_drive
Create Date: 2026-09-11
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006_guest_otp_default_off"
down_revision: Union[str, None] = "0005_google_drive"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(sa.text("UPDATE galleries SET require_guest_otp = false"))
    op.alter_column(
        "galleries",
        "require_guest_otp",
        existing_type=sa.Boolean(),
        server_default=sa.text("false"),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "galleries",
        "require_guest_otp",
        existing_type=sa.Boolean(),
        server_default=sa.text("true"),
        existing_nullable=False,
    )
