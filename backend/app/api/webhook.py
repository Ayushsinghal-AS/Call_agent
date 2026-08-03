import json

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.logging import get_logger
from app.schemas.call import WebhookAckResponse
from app.schemas.webhook import WebhookEnvelope
from app.services.database_service import ingest_webhook_event
from app.utils.security import SIGNATURE_HEADER, WebhookSignatureError, verify_elevenlabs_signature

router = APIRouter(prefix="/webhooks", tags=["webhooks"])
logger = get_logger(__name__)


@router.post("/call-status", response_model=WebhookAckResponse)
async def handle_call_status_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
    elevenlabs_signature: str | None = Header(default=None, alias=SIGNATURE_HEADER),
):
    """Configure this URL (`/webhooks/call-status`) in the ElevenLabs
    dashboard as the post-call webhook target. Handles both event types
    ElevenLabs sends: `post_call_transcription` and `call_initiation_failure`.
    """
    raw_body = await request.body()

    if settings.WEBHOOK_SECRET:
        try:
            verify_elevenlabs_signature(
                raw_body,
                elevenlabs_signature,
                settings.WEBHOOK_SECRET,
                settings.WEBHOOK_SIGNATURE_TOLERANCE_SECS,
            )
        except WebhookSignatureError as exc:
            logger.warning("Rejected webhook: signature verification failed (%s)", exc)
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    else:
        logger.warning("WEBHOOK_SECRET is not set — skipping signature verification (dev mode only)")

    try:
        payload = json.loads(raw_body)
    except json.JSONDecodeError as exc:
        logger.error("Rejected webhook: request body is not valid JSON")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON body") from exc

    try:
        envelope = WebhookEnvelope.model_validate(payload)
    except ValidationError as exc:
        logger.error("Rejected webhook: payload failed validation: %s", exc)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=exc.errors()) from exc

    try:
        call = await ingest_webhook_event(db, envelope.model_dump(mode="python"))
    except ValueError as exc:
        await db.rollback()
        logger.error("Rejected webhook: %s", exc)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        await db.rollback()
        logger.exception("Unexpected error while ingesting webhook event")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to process webhook"
        ) from exc

    return WebhookAckResponse(status="stored", conversation_id=call.conversation_id, event_type=call.event_type)
