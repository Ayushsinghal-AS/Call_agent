from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Call(Base):
    __tablename__ = "calls"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)

    lead_id: Mapped[int | None] = mapped_column(ForeignKey("leads.id", ondelete="SET NULL"), index=True)
    batch_id: Mapped[int | None] = mapped_column(ForeignKey("batches.id", ondelete="SET NULL"), index=True)

    # --- Event identity ---
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    call_connected: Mapped[bool] = mapped_column(Boolean, nullable=False)

    # --- Call identity / routing ---
    agent_id: Mapped[str | None] = mapped_column(String(64))
    agent_name: Mapped[str | None] = mapped_column(String(255))
    phone_number: Mapped[str | None] = mapped_column(String(32), index=True)
    direction: Mapped[str | None] = mapped_column(String(20))
    call_sid: Mapped[str | None] = mapped_column(String(64))

    # --- Status / outcome ---
    status: Mapped[str | None] = mapped_column(String(50))
    call_successful: Mapped[str | None] = mapped_column(String(20))
    outcome: Mapped[str | None] = mapped_column(String(50), index=True)
    voicemail_detected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # --- Timing / cost ---
    call_duration_secs: Mapped[int | None] = mapped_column(Integer)
    start_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cost_credits: Mapped[int | None] = mapped_column(Integer)
    cost_fiat: Mapped[float | None] = mapped_column(Float)
    termination_reason: Mapped[str | None] = mapped_column(Text)

    # --- Data collection results (connected calls) ---
    meeting_booked: Mapped[bool | None] = mapped_column(Boolean)
    meeting_date: Mapped[str | None] = mapped_column(String(100))
    meeting_time: Mapped[str | None] = mapped_column(String(100))
    email_confirmed: Mapped[bool | None] = mapped_column(Boolean)
    corrected_email: Mapped[str | None] = mapped_column(String(255))
    reschedule_requested: Mapped[bool | None] = mapped_column(Boolean)
    reschedule_time: Mapped[str | None] = mapped_column(String(100))
    lead_intent: Mapped[str | None] = mapped_column(String(50))
    call_summary: Mapped[str | None] = mapped_column(Text)
    transcript_summary: Mapped[str | None] = mapped_column(Text)
    call_summary_title: Mapped[str | None] = mapped_column(String(255))

    # --- Failure-only fields ---
    failure_reason: Mapped[str | None] = mapped_column(String(100))
    sip_response_code: Mapped[str | None] = mapped_column(String(10))
    twilio_error_code: Mapped[str | None] = mapped_column(String(20))
    error_message: Mapped[str | None] = mapped_column(Text)

    # --- Raw payload, always kept ---
    raw_payload: Mapped[dict] = mapped_column(JSONB, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
