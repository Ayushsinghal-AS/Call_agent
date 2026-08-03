from typing import Any

from pydantic import BaseModel, ConfigDict


class WebhookEnvelope(BaseModel):
    """Minimal shape every ElevenLabs webhook must have. Deliberately loose
    (extra="allow") — ElevenLabs' payload is large and evolving, and we only
    need `type` and `data` to route to the right extractor. Everything else
    is read defensively inside the extractor functions, never validated
    strictly, so new/renamed fields upstream can't break ingestion."""

    model_config = ConfigDict(extra="allow")

    type: str
    event_timestamp: int | None = None
    data: dict[str, Any]
