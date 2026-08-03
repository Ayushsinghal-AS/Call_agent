import io
from uuid import uuid4

import httpx
import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.logging import get_logger
from app.repositories.batches_repository import create_batch
from app.repositories.leads_repository import upsert_lead
from app.utils.phone import clean_phone

logger = get_logger(__name__)

REQUIRED_COLUMN = "phone_number"

# Columns expected in the uploaded lead sheet -> ElevenLabs dynamic_variable name.
# Matches the format already produced by convert_date.py / used by Batch_calling.py.
DYNAMIC_VAR_COLUMNS = {
    "email": "email",
    "title": "title",
    "company_name": "company_name",
    "industry": "industry",
}


def _read_leads_dataframe(file_bytes: bytes, filename: str) -> pd.DataFrame:
    buffer = io.BytesIO(file_bytes)
    if filename.lower().endswith(".csv"):
        df = pd.read_csv(buffer, dtype=str)
    else:
        df = pd.read_excel(buffer, dtype=str)
    return df.fillna("")


def _parse_leads(df: pd.DataFrame) -> list[dict]:
    if REQUIRED_COLUMN not in df.columns:
        raise ValueError(f"Uploaded file is missing the required '{REQUIRED_COLUMN}' column")

    leads = []
    skipped = 0
    for _, row in df.iterrows():
        phone = clean_phone(row.get(REQUIRED_COLUMN, ""))
        if not phone:
            skipped += 1
            continue

        full_name = str(row.get("Full Name", "")).strip()
        first_name = full_name.split(" ")[0] if full_name else ""

        last_email_sent_raw = str(row.get("last_email_sent", "")).strip()
        last_email_sent = None
        if last_email_sent_raw:
            parsed_date = pd.to_datetime(last_email_sent_raw, errors="coerce")
            if not pd.isna(parsed_date):
                last_email_sent = parsed_date.date()

        leads.append(
            {
                "phone_number": phone,
                "full_name": full_name or None,
                "first_name": first_name or None,
                "email": str(row.get("email", "")).strip() or None,
                "title": str(row.get("title", "")).strip() or None,
                "company_name": str(row.get("company_name", "")).strip() or None,
                "industry": str(row.get("industry", "")).strip() or None,
                "linkedin": str(row.get("Linkedin", "")).strip() or None,
                "last_email_sent": last_email_sent,
                "email_subject": str(row.get("email_subject", "")).strip() or None,
                "status": str(row.get("Status", "")).strip() or None,
                "sales_owner": str(row.get("Sales Owner", "")).strip() or None,
            }
        )

    if skipped:
        logger.warning("Skipped %d row(s) with no phone number", skipped)
    return leads


def _build_recipients(leads: list[dict]) -> list[dict]:
    """Builds the `recipients[]` shape ElevenLabs' batch-calling submit API
    expects — phone number at the top level, everything else as
    dynamic_variables the agent prompt can reference (ports the mapping from
    the legacy Batch_calling.py)."""
    recipients = []
    for lead in leads:
        dynamic_vars = {var_name: (lead.get(col) or "") for col, var_name in DYNAMIC_VAR_COLUMNS.items()}
        dynamic_vars["first_name"] = lead.get("first_name") or ""
        dynamic_vars["Full Name"] = lead.get("full_name") or ""
        dynamic_vars["Linkedin"] = lead.get("linkedin") or ""
        dynamic_vars["email_subject"] = lead.get("email_subject") or ""
        if lead.get("last_email_sent"):
            d = lead["last_email_sent"]
            dynamic_vars["last_email_sent"] = f"{d.month}/{d.day}/{d.year}"
        else:
            dynamic_vars["last_email_sent"] = ""

        recipients.append(
            {
                "phone_number": lead["phone_number"],
                "conversation_initiation_client_data": {"dynamic_variables": dynamic_vars},
            }
        )
    return recipients


async def _submit_batch_to_elevenlabs(recipients: list[dict], call_name: str, settings: Settings) -> str:
    payload = {
        "call_name": call_name,
        "agent_id": settings.ELEVENLABS_AGENT_ID,
        "agent_phone_number_id": settings.ELEVENLABS_PHONE_NUMBER_ID,
        "recipients": recipients,
        "target_concurrency_limit": 4,
    }
    headers = {"xi-api-key": settings.ELEVENLABS_API_KEY, "Content-Type": "application/json"}

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(settings.ELEVENLABS_BATCH_CALLING_URL, json=payload, headers=headers)
    response.raise_for_status()
    return response.json()["id"]


async def process_batch_upload(
    session: AsyncSession,
    file_bytes: bytes,
    filename: str,
    call_name: str,
    settings: Settings,
) -> dict:
    """Parses an uploaded lead file, upserts every lead, then either triggers
    a real ElevenLabs batch call or — when DRY_RUN_BATCH_CALLS is set —
    stubs out a fake batch_call_id so the pipeline can be tested end-to-end
    without spending real calling credits."""
    df = _read_leads_dataframe(file_bytes, filename)
    leads = _parse_leads(df)
    if not leads:
        raise ValueError("No valid leads found in the uploaded file (missing/empty phone_number column?)")

    for lead_fields in leads:
        await upsert_lead(session, lead_fields)

    if settings.DRY_RUN_BATCH_CALLS:
        batch_call_id = f"dryrun_{uuid4().hex}"
        logger.info("DRY_RUN_BATCH_CALLS enabled — skipping real ElevenLabs submission (%s)", batch_call_id)
    else:
        recipients = _build_recipients(leads)
        batch_call_id = await _submit_batch_to_elevenlabs(recipients, call_name, settings)

    batch = await create_batch(
        session,
        {
            "batch_call_id": batch_call_id,
            "call_name": call_name,
            "agent_id": settings.ELEVENLABS_AGENT_ID,
            "phone_number_id": settings.ELEVENLABS_PHONE_NUMBER_ID,
            "recipient_count": len(leads),
            "source_filename": filename,
            "scheduled_time_unix": None,
        },
    )
    await session.commit()

    return {"batch": batch, "leads_upserted": len(leads), "dry_run": settings.DRY_RUN_BATCH_CALLS}
