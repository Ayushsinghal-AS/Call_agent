from datetime import date, datetime

from fastapi import Query
from pydantic import BaseModel


class DashboardFilters(BaseModel):
    outcome: str | None = None
    industry: str | None = None
    lead_intent: str | None = None
    campaign: str | None = None       # maps to leads.email_subject
    region: str | None = None         # derived from phone_number, filtered post-fetch
    sales_owner: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    attempt_number: int | None = None
    search: str | None = None         # matches name or company


def dashboard_filters_query(
    outcome: str | None = Query(default=None),
    industry: str | None = Query(default=None),
    lead_intent: str | None = Query(default=None),
    campaign: str | None = Query(default=None),
    region: str | None = Query(default=None),
    sales_owner: str | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    attempt_number: int | None = Query(default=None, ge=1),
    search: str | None = Query(default=None),
) -> DashboardFilters:
    return DashboardFilters(
        outcome=outcome,
        industry=industry,
        lead_intent=lead_intent,
        campaign=campaign,
        region=region,
        sales_owner=sales_owner,
        date_from=date_from,
        date_to=date_to,
        attempt_number=attempt_number,
        search=search,
    )


class FilterOptions(BaseModel):
    outcomes: list[str]
    industries: list[str]
    lead_intents: list[str]
    campaigns: list[str]
    regions: list[str]
    sales_owners: list[str]


class KpiSummary(BaseModel):
    leads_called: int
    unique_companies: int
    total_calls: int
    live_conversation_rate: float
    meetings_booked: int
    meetings_booked_rate: float
    voicemail_rate: float
    dnc_rate: float
    undetermined_rate: float
    avg_call_duration_secs: float
    total_call_duration_secs: int
    avg_cost_per_call: float | None
    avg_cost_per_meeting_booked: float | None


class FunnelStage(BaseModel):
    stage: str
    count: int


class CountItem(BaseModel):
    label: str
    count: int


class CompanyOutcomeItem(BaseModel):
    company: str
    outcome: str
    count: int


class AccountRow(BaseModel):
    company: str
    industry: str | None
    contacts_called: int
    connected_live: int
    voicemail: int
    booked: int


class DashboardSummary(BaseModel):
    kpis: KpiSummary
    funnel: list[FunnelStage]
    outcome_distribution: list[CountItem]
    lead_intent_distribution: list[CountItem]
    industry_breakdown: list[CountItem]
    company_outcomes: list[CompanyOutcomeItem]
    duration_buckets: list[CountItem]
    accounts: list[AccountRow]


class CallDetailOut(BaseModel):
    conversation_id: str
    full_name: str | None
    company_name: str | None
    industry: str | None
    outcome: str | None
    call_connected: bool
    call_duration_secs: int | None
    lead_intent: str | None
    start_time: datetime | None
    campaign: str | None
    region: str | None
    sales_owner: str | None
    attempt_number: int
    call_summary: str | None


class PaginatedCalls(BaseModel):
    items: list[CallDetailOut]
    total: int
    limit: int
    offset: int
