"""Runtime heartbeat observations and indexed admission-window counts."""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "runtime_heartbeats",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("component", sa.String(20), nullable=False),
        sa.Column("started_at", sa.Float(), nullable=False),
        sa.Column("last_seen", sa.Float(), nullable=False),
        sa.Column("stopped", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_runtime_heartbeats_last_seen", "runtime_heartbeats", ["last_seen"])
    op.create_index("ix_incidents_created_at", "incidents", ["created_at"])


def downgrade():
    op.drop_index("ix_incidents_created_at", table_name="incidents")
    op.drop_table("runtime_heartbeats")
