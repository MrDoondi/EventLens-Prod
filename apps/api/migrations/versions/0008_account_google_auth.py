"""Add Google studio auth: google_sub + nullable password_hash.

Revision ID: 0008_account_google_auth
Revises: 0007_gallery_guest_expires
Create Date: 2026-09-11
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0008_account_google_auth"
down_revision: Union[str, None] = "0007_gallery_guest_expires"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "accounts",
        sa.Column("google_sub", sa.String(length=64), nullable=True),
    )
    op.create_index(op.f("ix_accounts_google_sub"), "accounts", ["google_sub"], unique=True)
    op.alter_column("accounts", "password_hash", existing_type=sa.Text(), nullable=True)


def downgrade() -> None:
    op.execute(
        "UPDATE accounts SET password_hash = '' WHERE password_hash IS NULL"
    )
    op.alter_column("accounts", "password_hash", existing_type=sa.Text(), nullable=False)
    op.drop_index(op.f("ix_accounts_google_sub"), table_name="accounts")
    op.drop_column("accounts", "google_sub")
