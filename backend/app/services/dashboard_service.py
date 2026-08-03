"""Aggregation logic for the sales dashboard. One shared filtered-row fetch
(`get_filtered_rows`) backs both the summary KPIs/charts endpoint and the
lead-detail table, so every number on the dashboard is computed from the
exact same row set for a given filter combination.

Aggregation itself runs in Python rather than SQL GROUP BY: `region` isn't a
stored column (derived from phone_number via the `phonenumbers` library) so
it can't be filtered/grouped in SQL, and at this data volume (hundreds to
low thousands of calls) materializing the filtered rows once and computing
every KPI/chart from that list in memory is simpler and plenty fast. If call
volume grows into the millions this should move to SQL aggregates instead.
"""

from collections import Counter, defaultdict
from datetime import timedelta

from sqlalchemy import Row, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.call import Call
from app.models.lead import Lead
from app.schemas.dashboard import (
    AccountRow,
    CompanyOutcomeItem,
    CountItem,
    DashboardFilters,
    DashboardSummary,
    FilterOptions,
    FunnelStage,
    KpiSummary,
)
from app.utils.region import derive_region

DURATION_BUCKETS = [
    (0, 15, "0-15s"),
    (16, 30, "16-30s"),
    (31, 60, "31-60s"),
    (61, 120, "61-120s"),
    (121, 300, "121-300s"),
    (301, None, "300s+"),
]

LIVE_CONVERSATION_EXCLUDED_OUTCOMES = {"voicemail", "no_answer_conversation"}


def _base_query():
    attempt_number = (
        func.row_number().over(partition_by=Call.phone_number, order_by=Call.created_at).label("attempt_number")
    )
    return (
        select(
            Call.conversation_id,
            Call.phone_number,
            Call.outcome,
            Call.call_connected,
            Call.voicemail_detected,
            Call.meeting_booked,
            Call.lead_intent,
            Call.call_duration_secs,
            Call.cost_fiat,
            Call.start_time,
            Call.created_at,
            Call.call_summary,
            Lead.full_name,
            Lead.company_name,
            Lead.industry,
            Lead.email_subject.label("campaign"),
            Lead.sales_owner,
            attempt_number,
        )
        .select_from(Call)
        .outerjoin(Lead, Call.lead_id == Lead.id)
    )


async def get_filtered_rows(session: AsyncSession, filters: DashboardFilters) -> list[Row]:
    """Applies every SQL-expressible filter (all except `region`, which is
    derived post-fetch) and returns the matching rows."""
    subq = _base_query().subquery()
    query = select(subq)

    conditions = []
    if filters.outcome:
        conditions.append(subq.c.outcome == filters.outcome)
    if filters.industry:
        conditions.append(subq.c.industry == filters.industry)
    if filters.lead_intent:
        conditions.append(subq.c.lead_intent == filters.lead_intent)
    if filters.campaign:
        conditions.append(subq.c.campaign == filters.campaign)
    if filters.sales_owner:
        conditions.append(subq.c.sales_owner == filters.sales_owner)
    if filters.attempt_number:
        conditions.append(subq.c.attempt_number == filters.attempt_number)
    if filters.date_from:
        conditions.append(func.coalesce(subq.c.start_time, subq.c.created_at) >= filters.date_from)
    if filters.date_to:
        conditions.append(
            func.coalesce(subq.c.start_time, subq.c.created_at) < filters.date_to + timedelta(days=1)
        )
    if filters.search:
        pattern = f"%{filters.search.strip().lower()}%"
        conditions.append(
            or_(func.lower(subq.c.full_name).like(pattern), func.lower(subq.c.company_name).like(pattern))
        )

    if conditions:
        query = query.where(and_(*conditions))

    result = await session.execute(query)
    rows = result.all()

    if filters.region:
        rows = [r for r in rows if derive_region(r.phone_number) == filters.region]

    return rows


def _duration_bucket(secs: int | None) -> str | None:
    if secs is None:
        return None
    for low, high, label in DURATION_BUCKETS:
        if secs >= low and (high is None or secs <= high):
            return label
    return None


def build_summary(rows: list[Row]) -> DashboardSummary:
    total_calls = len(rows)
    unique_phones = {r.phone_number for r in rows if r.phone_number}
    companies = {r.company_name for r in rows if r.company_name}

    connected = [r for r in rows if r.call_connected]
    live_conversations = [r for r in connected if r.outcome not in LIVE_CONVERSATION_EXCLUDED_OUTCOMES]
    meetings_booked = [r for r in rows if r.meeting_booked is True]
    voicemail_count = sum(1 for r in rows if r.outcome == "voicemail")
    dnc_count = sum(1 for r in rows if r.outcome == "dnc_requested")
    undetermined_count = sum(1 for r in rows if r.outcome == "undetermined")

    durations = [r.call_duration_secs for r in rows if r.call_duration_secs is not None]
    costs = [r.cost_fiat for r in rows if r.cost_fiat is not None]

    def rate(n: int) -> float:
        return round(n / total_calls, 4) if total_calls else 0.0

    kpis = KpiSummary(
        leads_called=len(unique_phones),
        unique_companies=len(companies),
        total_calls=total_calls,
        live_conversation_rate=rate(len(live_conversations)),
        meetings_booked=len(meetings_booked),
        meetings_booked_rate=rate(len(meetings_booked)),
        voicemail_rate=rate(voicemail_count),
        dnc_rate=rate(dnc_count),
        undetermined_rate=rate(undetermined_count),
        avg_call_duration_secs=round(sum(durations) / len(durations), 1) if durations else 0.0,
        total_call_duration_secs=sum(durations),
        avg_cost_per_call=round(sum(costs) / len(costs), 4) if costs else None,
        avg_cost_per_meeting_booked=(
            round(sum(costs) / len(meetings_booked), 4) if costs and meetings_booked else None
        ),
    )

    funnel = [
        FunnelStage(stage="Total Called", count=total_calls),
        FunnelStage(stage="Connected", count=len(connected)),
        FunnelStage(stage="Live Conversation", count=len(live_conversations)),
        FunnelStage(stage="Meeting Booked", count=len(meetings_booked)),
    ]

    outcome_counts = Counter(r.outcome for r in rows if r.outcome)
    outcome_distribution = [
        CountItem(label=label, count=count) for label, count in outcome_counts.most_common()
    ]

    intent_counts = Counter(r.lead_intent for r in rows if r.lead_intent)
    lead_intent_distribution = [
        CountItem(label=label, count=count) for label, count in intent_counts.most_common()
    ]

    industry_counts = Counter(r.industry for r in rows if r.industry)
    industry_breakdown = [
        CountItem(label=label, count=count) for label, count in industry_counts.most_common(8)
    ]

    company_call_counts = Counter(r.company_name for r in rows if r.company_name)
    top_companies = {c for c, _ in company_call_counts.most_common(10)}
    company_outcome_counts: Counter[tuple[str, str]] = Counter()
    for r in rows:
        if r.company_name in top_companies and r.outcome:
            company_outcome_counts[(r.company_name, r.outcome)] += 1
    company_outcomes = [
        CompanyOutcomeItem(company=company, outcome=outcome, count=count)
        for (company, outcome), count in sorted(
            company_outcome_counts.items(), key=lambda kv: (-company_call_counts[kv[0][0]], kv[0][0])
        )
    ]

    duration_counts = Counter(_duration_bucket(r.call_duration_secs) for r in rows)
    duration_counts.pop(None, None)
    duration_buckets = [
        CountItem(label=label, count=duration_counts.get(label, 0))
        for _, _, label in DURATION_BUCKETS
        if duration_counts.get(label, 0) > 0
    ]

    by_company: dict[str, list[Row]] = defaultdict(list)
    for r in rows:
        if r.company_name:
            by_company[r.company_name].append(r)
    accounts = [
        AccountRow(
            company=company,
            industry=next((r.industry for r in company_rows if r.industry), None),
            contacts_called=len(company_rows),
            connected_live=sum(1 for r in company_rows if r.call_connected),
            voicemail=sum(1 for r in company_rows if r.outcome == "voicemail"),
            booked=sum(1 for r in company_rows if r.meeting_booked is True),
        )
        for company, company_rows in by_company.items()
        if len(company_rows) >= 3
    ]
    accounts.sort(key=lambda a: -a.contacts_called)

    return DashboardSummary(
        kpis=kpis,
        funnel=funnel,
        outcome_distribution=outcome_distribution,
        lead_intent_distribution=lead_intent_distribution,
        industry_breakdown=industry_breakdown,
        company_outcomes=company_outcomes,
        duration_buckets=duration_buckets,
        accounts=accounts,
    )


async def get_filter_options(session: AsyncSession) -> FilterOptions:
    rows = await get_filtered_rows(session, DashboardFilters())
    regions = sorted({derive_region(r.phone_number) for r in rows if derive_region(r.phone_number)})
    return FilterOptions(
        outcomes=sorted({r.outcome for r in rows if r.outcome}),
        industries=sorted({r.industry for r in rows if r.industry}),
        lead_intents=sorted({r.lead_intent for r in rows if r.lead_intent}),
        campaigns=sorted({r.campaign for r in rows if r.campaign}),
        regions=regions,
        sales_owners=sorted({r.sales_owner for r in rows if r.sales_owner}),
    )
