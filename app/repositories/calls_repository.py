from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.call import Call

_UPDATABLE_COLUMNS = [
    "lead_id",
    "batch_id",
    "event_type",
    "call_connected",
    "agent_id",
    "agent_name",
    "phone_number",
    "direction",
    "call_sid",
    "status",
    "call_successful",
    "outcome",
    "voicemail_detected",
    "call_duration_secs",
    "start_time",
    "end_time",
    "cost_credits",
    "cost_fiat",
    "termination_reason",
    "meeting_booked",
    "meeting_date",
    "meeting_time",
    "email_confirmed",
    "corrected_email",
    "reschedule_requested",
    "reschedule_time",
    "lead_intent",
    "call_summary",
    "transcript_summary",
    "call_summary_title",
    "failure_reason",
    "sip_response_code",
    "twilio_error_code",
    "error_message",
    "raw_payload",
]


async def upsert_call(session: AsyncSession, call_fields: dict) -> Call:
    """Insert a call by conversation_id, or overwrite it if ElevenLabs retries
    the same webhook delivery (idempotency). Unlike leads, we fully overwrite
    on conflict — the incoming payload for a given conversation_id is always
    the authoritative, complete picture for that event."""
    stmt = insert(Call).values(**call_fields)
    update_set = {col: getattr(stmt.excluded, col) for col in _UPDATABLE_COLUMNS if col in call_fields}
    stmt = stmt.on_conflict_do_update(
        index_elements=[Call.conversation_id],
        set_=update_set,
    ).returning(Call)

    result = await session.execute(stmt)
    return result.scalar_one()


async def get_call_by_conversation_id(session: AsyncSession, conversation_id: str) -> Call | None:
    result = await session.execute(select(Call).where(Call.conversation_id == conversation_id))
    return result.scalar_one_or_none()


async def list_calls(session: AsyncSession, limit: int = 50, offset: int = 0) -> list[Call]:
    result = await session.execute(
        select(Call).order_by(Call.created_at.desc()).limit(limit).offset(offset)
    )
    return list(result.scalars().all())
