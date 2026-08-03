from datetime import datetime

from pydantic import BaseModel, ConfigDict


class BatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    batch_call_id: str
    call_name: str | None
    agent_id: str | None
    phone_number_id: str | None
    recipient_count: int | None
    source_filename: str | None
    scheduled_time_unix: int | None
    created_at: datetime


class BatchUploadResponse(BaseModel):
    batch: BatchOut
    leads_upserted: int
    dry_run: bool
