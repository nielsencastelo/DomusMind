"""Event history: settings, events, coverage and source state.

Revision ID: 005
Revises: 004
Create Date: 2026-12-25
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "005"
down_revision = "004"
branch_labels = None
depends_on = None

_when = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "history_settings",
        sa.Column("home", sa.String(50), primary_key=True),
        sa.Column("enabled", sa.Boolean, nullable=False),
        sa.Column("retention_days", sa.Integer, nullable=False),
        sa.Column("since", _when, nullable=False),
    )
    op.create_table(
        "events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("home", sa.String(50), nullable=False),
        sa.Column("source", sa.String(30), nullable=False),
        sa.Column("source_event_id", sa.String(200), nullable=False),
        sa.Column("area", sa.String(100), nullable=False),
        sa.Column("camera", sa.String(100)),
        sa.Column("label", sa.String(50), nullable=False),
        sa.Column("summary", sa.String(500), nullable=False),
        sa.Column("occurred_at", _when, nullable=False),
        sa.Column("ended_at", _when),
        sa.Column("simulated", sa.Boolean, nullable=False),
        sa.UniqueConstraint("home", "source", "source_event_id", name="uq_events_source"),
    )
    op.create_index("ix_events_home_time", "events", ["home", "occurred_at", "id"])
    op.create_table(
        "event_coverage",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("home", sa.String(50), nullable=False),
        sa.Column("source", sa.String(30), nullable=False),
        sa.Column("camera", sa.String(100), nullable=False),
        sa.Column("area", sa.String(100), nullable=False),
        sa.Column("start", _when, nullable=False),
        sa.Column("end", _when, nullable=False),
    )
    op.create_index("ix_event_coverage_home_end", "event_coverage", ["home", "end"])
    op.create_table(
        "event_sources",
        sa.Column("home", sa.String(50), primary_key=True),
        sa.Column("source", sa.String(30), primary_key=True),
        sa.Column("synced_to", _when),
        sa.Column("last_ok_at", _when),
        sa.Column("failed", sa.Boolean, nullable=False),
        sa.Column("message", sa.String(200), nullable=False),
    )


def downgrade() -> None:
    for table in ("event_sources", "event_coverage", "events", "history_settings"):
        op.drop_table(table)
