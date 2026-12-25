"""Automation proposals, alert preferences, alerts and device observations.

Revision ID: 007
Revises: 006
Create Date: 2026-12-25
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "007"
down_revision = "006"
branch_labels = None
depends_on = None

_when = sa.DateTime(timezone=True)
_id = postgresql.UUID(as_uuid=True)


def upgrade() -> None:
    op.create_table(
        "proposals",
        sa.Column("id", _id, primary_key=True),
        sa.Column("home", sa.String(50), nullable=False),
        sa.Column("key", sa.String(100), nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("state", sa.String(20), nullable=False),
        sa.Column("rule", postgresql.JSONB, nullable=False),
        sa.Column("reason", sa.String(500), nullable=False),
        sa.Column("valid_until", _when, nullable=False),
        sa.Column("created_at", _when, nullable=False),
        sa.Column("decided_at", _when),
        sa.Column("decided_by", _id, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.UniqueConstraint("home", "key", name="uq_proposals_key"),
    )
    op.create_table(
        "alert_settings",
        sa.Column("user_id", _id, sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("home", sa.String(50), nullable=False),
        sa.Column("enabled", sa.Boolean, nullable=False),
        sa.Column("light_hours", sa.Integer, nullable=False),
        sa.Column("person_seen", sa.Boolean, nullable=False),
        sa.Column("quiet_start", sa.String(5), nullable=False),
        sa.Column("quiet_end", sa.String(5), nullable=False),
        sa.Column("max_per_day", sa.Integer, nullable=False),
        sa.Column("since", _when, nullable=False),
    )
    op.create_table(
        "alerts",
        sa.Column("id", _id, primary_key=True),
        sa.Column("user_id", _id, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("key", sa.String(300), nullable=False),
        sa.Column("kind", sa.String(30), nullable=False),
        sa.Column("message", sa.String(300), nullable=False),
        sa.Column("created_at", _when, nullable=False),
        sa.Column("seen_at", _when),
        sa.UniqueConstraint("user_id", "key", name="uq_alerts_key"),
    )
    op.create_table(
        "device_observations",
        sa.Column("entity_id", sa.String(200), primary_key=True),
        sa.Column("state", sa.String(50), nullable=False),
        sa.Column("since", _when, nullable=False),
        sa.Column("last_seen", _when, nullable=False),
    )


def downgrade() -> None:
    for table in ("device_observations", "alerts", "alert_settings", "proposals"):
        op.drop_table(table)
