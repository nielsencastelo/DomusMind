"""Facts a person asked to remember, with owner, scope and validity.

Revision ID: 006
Revises: 005
Create Date: 2026-12-25
"""

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision = "006"
down_revision = "005"
branch_labels = None
depends_on = None

_when = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "facts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("home", sa.String(50), nullable=False),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scope", sa.String(20), nullable=False),
        sa.Column("content", sa.String(500), nullable=False),
        sa.Column("origin", sa.String(20), nullable=False),
        sa.Column("evidence", sa.String(600)),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("valid_from", _when, nullable=False),
        sa.Column("valid_until", _when),
        sa.Column("expires_at", _when),
        sa.Column("created_at", _when, nullable=False),
        sa.Column("updated_at", _when, nullable=False),
        sa.Column("embedding", Vector(768)),
    )
    op.create_index("ix_facts_owner", "facts", ["owner_id"])
    op.create_index("ix_facts_home_scope", "facts", ["home", "scope"])


def downgrade() -> None:
    op.drop_table("facts")
