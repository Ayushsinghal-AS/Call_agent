import json
import os
import re
from datetime import datetime

import pandas as pd
from fastapi import FastAPI, Request
import uvicorn

app = FastAPI()

# ============================================================
# POST-CALL WEBHOOK (existing) — stores every event as a file
# ============================================================

PAYLOAD_DIR = "webhook_payloads"
os.makedirs(PAYLOAD_DIR, exist_ok=True)


@app.post("/webhook")
async def handle_webhook(request: Request):
    payload = await request.json()

    data = payload.get("data", {}) if isinstance(payload.get("data"), dict) else {}
    conversation_id = data.get("conversation_id") or payload.get("conversation_id") or "unknown"
    event_type = payload.get("type", "event")

    # Pull phone number, trying a few likely locations in the payload
    phone = (
        data.get("phone_number")
        or payload.get("phone_number")
        or data.get("metadata", {}).get("phone_number")
        or "unknown_number"
    )
    # sanitize for filesystem (strip + and other risky chars)
    safe_phone = "".join(c if c.isalnum() else "_" for c in str(phone))

    timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%S%f")
    filename = f"{safe_phone}__{event_type}__{timestamp}.json"
    filepath = os.path.join(PAYLOAD_DIR, filename)

    # Store the payload exactly as received, no transformation
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"Stored event: {event_type} (phone={safe_phone}, conversation_id={conversation_id}) -> {filename}")
    return {"status": "stored"}


# ============================================================
# INBOUND CALL PERSONALIZATION WEBHOOK
# ElevenLabs calls this BEFORE connecting an inbound call.
# We look up the caller's number in the leads sheet and return
# dynamic_variables so the agent already knows who it's talking to.
# ============================================================

EXCEL_PATH = r"D:\Medtronic\Sales Outbound Call Agent\Automate ROUs Prospect List Final.xlsx"
SHEET_NAME = "Sheet1"

# Fallback values used when a caller ISN'T found in the sheet.
# These MUST cover every dynamic variable your agent prompt references,
# or ElevenLabs will reject the call for missing required variables.
DEFAULT_VARS = {
    "first_name": "there",
    "company_name": "your company",
    "title": "",
    "industry": "",
    "email": "",
    "last_email_sent": "",
    "email_subject": "",
}

_leads_by_phone = {}  # normalized phone -> dynamic_variables dict


def normalize_phone(raw):
    """Keep only digits, then use the last 10 digits so +91XXXXXXXXXX,
    91XXXXXXXXXX, and XXXXXXXXXX all match the same lead."""
    digits = re.sub(r"\D", "", str(raw or ""))
    return digits[-10:] if len(digits) >= 10 else digits


def load_leads_lookup():
    global _leads_by_phone
    df = pd.read_excel(EXCEL_PATH, sheet_name=SHEET_NAME, dtype=str)
    df = df.fillna("")

    if "last_email_sent" in df.columns:
        df["last_email_sent"] = (
            pd.to_datetime(df["last_email_sent"], errors="coerce")
            .dt.strftime("%#m/%#d/%Y")  # Windows; use %-m/%-d/%Y on Mac/Linux
            .fillna("")
        )

    lookup = {}
    for _, row in df.iterrows():
        phone = normalize_phone(row.get("phone_number", ""))
        if not phone:
            continue

        full_name = str(row.get("Full Name", "")).strip()
        first_name = full_name.split(" ")[0] if full_name else DEFAULT_VARS["first_name"]

        lookup[phone] = {
            "first_name": first_name,
            "company_name": str(row.get("company_name", "")).strip() or DEFAULT_VARS["company_name"],
            "title": str(row.get("title", "")).strip(),
            "industry": str(row.get("industry", "")).strip(),
            "email": str(row.get("email", "")).strip(),
            "last_email_sent": str(row.get("last_email_sent", "")).strip(),
            "email_subject": str(row.get("email_subject", "")).strip(),
        }

    _leads_by_phone = lookup
    print(f"Loaded {len(_leads_by_phone)} leads into inbound lookup table")


load_leads_lookup()  # build lookup once at startup


@app.post("/inbound-webhook")
async def handle_inbound_webhook(request: Request):
    payload = await request.json()

    caller_id = payload.get("caller_id") or payload.get("from") or ""
    called_number = payload.get("called_number", "")
    call_sid = payload.get("call_sid", "")

    normalized = normalize_phone(caller_id)
    lead_vars = _leads_by_phone.get(normalized)

    if lead_vars:
        print(f"Inbound call from {caller_id} — matched lead: {lead_vars['first_name']} / {lead_vars['company_name']}")
        dynamic_variables = lead_vars
    else:
        print(f"Inbound call from {caller_id} — no match found, using defaults")
        dynamic_variables = DEFAULT_VARS

    return {
        "type": "conversation_initiation_client_data",
        "dynamic_variables": dynamic_variables,
    }


# Optional: hit this manually to reload the sheet without restarting the server
@app.post("/inbound-webhook/reload")
async def reload_leads():
    load_leads_lookup()
    return {"status": "reloaded", "count": len(_leads_by_phone)}


if __name__ == "__main__":
    uvicorn.run(app, host="localhost", port=8000)