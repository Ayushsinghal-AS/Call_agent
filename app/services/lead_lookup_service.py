from sqlalchemy.ext.asyncio import AsyncSession

from app.models.lead import Lead
from app.repositories.leads_repository import find_lead_for_inbound_call
from app.schemas.lead import DynamicVariables


def _lead_to_dynamic_variables(lead: Lead) -> DynamicVariables:
    return DynamicVariables(
        first_name=lead.first_name or "there",
        company_name=lead.company_name or "your company",
        title=lead.title or "",
        industry=lead.industry or "",
        email=lead.email or "",
        last_email_sent=(
            f"{lead.last_email_sent.month}/{lead.last_email_sent.day}/{lead.last_email_sent.year}"
            if lead.last_email_sent
            else ""
        ),
        email_subject=lead.email_subject or "",
    )


async def get_dynamic_variables_for_caller(session: AsyncSession, caller_id: str) -> DynamicVariables:
    """Looks up an inbound caller in the `leads` table (replaces the old
    Excel-file lookup in webhook.py) so ElevenLabs can personalize the call.
    Falls back to generic defaults when the caller isn't a known lead —
    ElevenLabs rejects the call if any dynamic variable referenced by the
    agent prompt is missing, so every field here must always have a value.
    """
    lead = await find_lead_for_inbound_call(session, caller_id)
    if lead is None:
        return DynamicVariables()
    return _lead_to_dynamic_variables(lead)
