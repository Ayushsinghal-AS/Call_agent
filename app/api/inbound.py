from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.lead import InboundCallRequest, InboundWebhookResponse
from app.services.lead_lookup_service import get_dynamic_variables_for_caller

router = APIRouter(prefix="/webhooks", tags=["inbound"])


@router.post("/inbound-call", response_model=InboundWebhookResponse)
async def handle_inbound_call(payload: InboundCallRequest, db: AsyncSession = Depends(get_db)):
    """ElevenLabs calls this before connecting an inbound call so the agent
    can be personalized. Looks the caller up in the `leads` table (populated
    by webhook ingestion and batch uploads) instead of the old per-request
    Excel read in webhook.py."""
    caller_id = payload.caller_id or payload.from_number or ""
    dynamic_variables = await get_dynamic_variables_for_caller(db, caller_id)
    return InboundWebhookResponse(dynamic_variables=dynamic_variables)


@router.post("/inbound-call/reload")
async def reload_inbound_lookup():
    # Kept only for compatibility with the old webhook.py contract: lookups
    # now always read live from Postgres, so there's no cache to refresh.
    return {"status": "reloaded", "note": "lookup reads live from the database; no cache to refresh"}
