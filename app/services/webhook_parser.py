from dataclasses import dataclass
from typing import Any

from app.services.metadata_extractor import (
    extract_call_initiation_failure,
    extract_post_call_transcription,
)

KNOWN_EVENT_TYPES = {
    "post_call_transcription": extract_post_call_transcription,
    "call_initiation_failure": extract_call_initiation_failure,
}


@dataclass
class ParsedWebhook:
    call_fields: dict
    lead_fields: dict | None
    batch_call_id: str | None
    recognized: bool


def parse_webhook_payload(payload: dict[str, Any]) -> ParsedWebhook:
    event_type = payload.get("type", "unknown")
    extractor = KNOWN_EVENT_TYPES.get(event_type)

    if extractor is None:
        # Unrecognized event type — store what we can without guessing at a
        # schema. Still keyed by conversation_id when present so it can be
        # reconciled with other events for the same call later.
        data = payload.get("data", {}) if isinstance(payload.get("data"), dict) else {}
        call_fields = {
            "conversation_id": data.get("conversation_id") or payload.get("conversation_id"),
            "event_type": event_type,
            "call_connected": False,
            "outcome": "unrecognized_event_type",
            "voicemail_detected": False,
            "raw_payload": payload,
        }
        return ParsedWebhook(call_fields=call_fields, lead_fields=None, batch_call_id=None, recognized=False)

    result = extractor(payload)
    return ParsedWebhook(
        call_fields=result["call"],
        lead_fields=result["lead"],
        batch_call_id=result["batch_call_id"],
        recognized=True,
    )
