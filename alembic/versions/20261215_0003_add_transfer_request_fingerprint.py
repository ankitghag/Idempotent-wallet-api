"""Store transfer request fingerprints for idempotency validation.

Revision ID: 20261215_0003
Revises: 20261211_0002
Create Date: 2026-12-15
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261215_0003"
down_revision: Union[str, None] = "20261211_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Nullable so rows created before this migration remain valid.
    op.add_column("transfers", sa.Column("request_fingerprint", sa.String(length=64), nullable=True))


def downgrade() -> None:
    op.drop_column("transfers", "request_fingerprint")
