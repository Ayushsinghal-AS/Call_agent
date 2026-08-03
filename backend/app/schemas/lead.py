from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class LeadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    phone_number: str
    full_name: str | None
    first_name: str | None
    email: str | None
    title: str | None
    company_name: str | None
    industry: str | None
    linkedin: str | None
    last_email_sent: date | None
    email_subject: str | None
    status: str | None
    sales_owner: str | None
    created_at: datetime
    updated_at: datetime


class DynamicVariables(BaseModel):
    """Shape returned to ElevenLabs for inbound-call personalization."""

    first_name: str = "there"
    company_name: str = "your company"
    title: str = ""
    industry: str = ""
    email: str = ""
    last_email_sent: str = ""
    email_subject: str = ""


class InboundWebhookResponse(BaseModel):
    type: str = "conversation_initiation_client_data"
    dynamic_variables: DynamicVariables


class InboundCallRequest(BaseModel):
    """Shape ElevenLabs posts before connecting an inbound call. Field names
    vary slightly by integration, so several aliases are accepted."""

    model_config = ConfigDict(populate_by_name=True)

    caller_id: str | None = None
    from_number: str | None = Field(default=None, alias="from")
    called_number: str | None = None
    call_sid: str | None = None
