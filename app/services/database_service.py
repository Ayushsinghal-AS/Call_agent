from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.call import Call
from app.repositories.batches_repository import get_or_create_placeholder_batch
from app.repositories.calls_repository import upsert_call
from app.repositories.leads_repository import upsert_lead
from app.services.webhook_parser import ParsedWebhook, parse_webhook_payload

logger = get_logger(__name__)


async def ingest_webhook_event(session: AsyncSession, payload: dict) -> Call:
    """Parses a raw webhook payload and persists it: upserts the lead (if
    dynamic_variables are present), resolves/creates the batch link (if a
    batch_call_id is present), then upserts the call row itself. Runs as one
    transaction — commit only happens if every step succeeds; any exception
    propagates and the caller (the API route) is responsible for the
    session's rollback via its `async with` context.
    """
    parsed: ParsedWebhook = parse_webhook_payload(payload)
    call_fields = dict(parsed.call_fields)

    if not call_fields.get("conversation_id"):
        raise ValueError("Webhook payload is missing a conversation_id — cannot store or dedupe it")

    if parsed.lead_fields and parsed.lead_fields.get("phone_number"):
        lead = await upsert_lead(session, parsed.lead_fields)
        call_fields["lead_id"] = lead.id
    else:
        call_fields["lead_id"] = None

    if parsed.batch_call_id:
        batch = await get_or_create_placeholder_batch(session, parsed.batch_call_id)
        call_fields["batch_id"] = batch.id if batch else None
    else:
        call_fields["batch_id"] = None

    call = await upsert_call(session, call_fields)
    await session.commit()

    logger.info(
        "Ingested webhook event: type=%s conversation_id=%s outcome=%s recognized=%s",
        call_fields.get("event_type"),
        call_fields.get("conversation_id"),
        call_fields.get("outcome"),
        parsed.recognized,
    )
    return call
