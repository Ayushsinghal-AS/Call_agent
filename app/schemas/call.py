from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CallOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: str
    lead_id: int | None
    batch_id: int | None

    event_type: str
    call_connected: bool

    agent_id: str | None
    agent_name: str | None
    phone_number: str | None
    direction: str | None
    call_sid: str | None

    status: str | None
    call_successful: str | None
    outcome: str | None
    voicemail_detected: bool

    call_duration_secs: int | None
    start_time: datetime | None
    end_time: datetime | None
    cost_credits: int | None
    cost_fiat: float | None
    termination_reason: str | None

    meeting_booked: bool | None
    meeting_date: str | None
    meeting_time: str | None
    email_confirmed: bool | None
    corrected_email: str | None
    reschedule_requested: bool | None
    reschedule_time: str | None
    lead_intent: str | None
    call_summary: str | None
    transcript_summary: str | None
    call_summary_title: str | None

    failure_reason: str | None
    sip_response_code: str | None
    twilio_error_code: str | None
    error_message: str | None

    created_at: datetime
    updated_at: datetime


class WebhookAckResponse(BaseModel):
    status: str
    conversation_id: str | None = None
    event_type: str | None = None
