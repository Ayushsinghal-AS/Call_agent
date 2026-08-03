"""initial schema — leads, batches, calls

Revision ID: 0001
Revises:
Create Date: 2026-07-31

Mirrors schema.sql exactly. If you already ran schema.sql by hand against a
fresh database, stamp this revision instead of running it:
    alembic stamp 0001
"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "leads",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("phone_number", sa.String(32), nullable=False),
        sa.Column("full_name", sa.String(255)),
        sa.Column("first_name", sa.String(100)),
        sa.Column("email", sa.String(255)),
        sa.Column("title", sa.String(255)),
        sa.Column("company_name", sa.String(255)),
        sa.Column("industry", sa.String(255)),
        sa.Column("linkedin", sa.String(500)),
        sa.Column("last_email_sent", sa.Date()),
        sa.Column("email_subject", sa.String(500)),
        sa.Column("status", sa.String(100)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("phone_number", name="uq_leads_phone_number"),
    )
    op.create_index("ix_leads_phone_number", "leads", ["phone_number"])

    op.create_table(
        "batches",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("batch_call_id", sa.String(64), nullable=False),
        sa.Column("call_name", sa.String(255)),
        sa.Column("agent_id", sa.String(64)),
        sa.Column("phone_number_id", sa.String(64)),
        sa.Column("recipient_count", sa.Integer()),
        sa.Column("source_filename", sa.String(500)),
        sa.Column("scheduled_time_unix", sa.BigInteger()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("batch_call_id", name="uq_batches_batch_call_id"),
    )
    op.create_index("ix_batches_batch_call_id", "batches", ["batch_call_id"])

    op.create_table(
        "calls",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("conversation_id", sa.String(64), nullable=False),
        sa.Column("lead_id", sa.Integer(), sa.ForeignKey("leads.id", ondelete="SET NULL")),
        sa.Column("batch_id", sa.Integer(), sa.ForeignKey("batches.id", ondelete="SET NULL")),
        sa.Column("event_type", sa.String(50), nullable=False),
        sa.Column("call_connected", sa.Boolean(), nullable=False),
        sa.Column("agent_id", sa.String(64)),
        sa.Column("agent_name", sa.String(255)),
        sa.Column("phone_number", sa.String(32)),
        sa.Column("direction", sa.String(20)),
        sa.Column("call_sid", sa.String(64)),
        sa.Column("status", sa.String(50)),
        sa.Column("call_successful", sa.String(20)),
        sa.Column("outcome", sa.String(50)),
        sa.Column("voicemail_detected", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("call_duration_secs", sa.Integer()),
        sa.Column("start_time", sa.DateTime(timezone=True)),
        sa.Column("end_time", sa.DateTime(timezone=True)),
        sa.Column("cost_credits", sa.Integer()),
        sa.Column("cost_fiat", sa.Float()),
        sa.Column("termination_reason", sa.Text()),
        sa.Column("meeting_booked", sa.Boolean()),
        sa.Column("meeting_date", sa.String(100)),
        sa.Column("meeting_time", sa.String(100)),
        sa.Column("email_confirmed", sa.Boolean()),
        sa.Column("corrected_email", sa.String(255)),
        sa.Column("reschedule_requested", sa.Boolean()),
        sa.Column("reschedule_time", sa.String(100)),
        sa.Column("lead_intent", sa.String(50)),
        sa.Column("call_summary", sa.Text()),
        sa.Column("transcript_summary", sa.Text()),
        sa.Column("call_summary_title", sa.String(255)),
        sa.Column("failure_reason", sa.String(100)),
        sa.Column("sip_response_code", sa.String(10)),
        sa.Column("twilio_error_code", sa.String(20)),
        sa.Column("error_message", sa.Text()),
        sa.Column("raw_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("conversation_id", name="uq_calls_conversation_id"),
    )
    op.create_index("ix_calls_conversation_id", "calls", ["conversation_id"])
    op.create_index("ix_calls_phone_number", "calls", ["phone_number"])
    op.create_index("ix_calls_lead_id", "calls", ["lead_id"])
    op.create_index("ix_calls_batch_id", "calls", ["batch_id"])
    op.create_index("ix_calls_outcome", "calls", ["outcome"])
    op.create_index("ix_calls_created_at", "calls", ["created_at"])
    op.create_index("ix_calls_raw_payload_gin", "calls", ["raw_payload"], postgresql_using="gin")


def downgrade() -> None:
    op.drop_table("calls")
    op.drop_table("batches")
    op.drop_table("leads")
