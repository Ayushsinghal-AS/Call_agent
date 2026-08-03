

import os
from datetime import timedelta, timezone
import datetime

import requests
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

# Read from .env instead of hardcoding — this key was previously committed in
# plaintext here and must be treated as compromised; rotate it in the
# ElevenLabs dashboard and set the new value as ELEVENLABS_API_KEY in .env.
API_KEY = os.environ["ELEVENLABS_API_KEY"]
AGENT_ID = os.getenv("ELEVENLABS_AGENT_ID", "agent_5201kwef0mjmebnt49nv84z47mge")  # voice agent
PHONE_NUMBER_ID = os.getenv("ELEVENLABS_PHONE_NUMBER_ID", "phnum_8401kkb9e7kxe5v80xqx56fd6thj")

# ---- Excel input settings ----
EXCEL_PATH = r"D:\Medtronic\Sales Outbound Call Agent\Automate ROUs Prospect List Final.xlsx"   # path to your input excel file
SHEET_NAME = 0      # sheet name (string) or index (int)

# Column in the excel that holds the phone number (goes at the top level of the recipient)
PHONE_COLUMN = "phone_number"

# Remaining columns get sent as dynamic_variables to the agent.
# key = column name in the excel, value = variable name the agent expects.
# Edit this mapping if your excel headers differ from these.
# NOTE: first_name is NOT listed here — it's derived from "Full Name" below.
DYNAMIC_VAR_COLUMNS = {
    "company_name": "company_name",
    "title": "title",
    "industry": "industry",
    "email": "email",
    "last_email_sent": "last_email_sent",
    "email_subject": "email_subject",
}

# ---- Call settings ----
CALL_NAME = "Automated ROU Prospect Call 14th July"  # name of the call campaign (for your reference in the dashboard)
CONCURRENCY = 4  # max simultaneous calls for this batch

# ---- Scheduling settings ----
# Set to True to schedule the batch instead of firing immediately.
SCHEDULE_CALL = True
 
# Desired trigger time in IST (24-hour format). Example below = 11:00 PM IST.
SCHEDULE_YEAR = 2026
SCHEDULE_MONTH = 7
SCHEDULE_DAY = 9
SCHEDULE_HOUR_IST = 23   # 11 PM
SCHEDULE_MINUTE_IST = 0
 
IST_OFFSET = timedelta(hours=5, minutes=30)
 
 
def get_scheduled_time_unix():
    """Convert the IST date/time above into a UTC unix timestamp."""
    ist_dt = datetime(
        SCHEDULE_YEAR, SCHEDULE_MONTH, SCHEDULE_DAY,
        SCHEDULE_HOUR_IST, SCHEDULE_MINUTE_IST
    )
    ist_tz = timezone(IST_OFFSET)
    ist_aware = ist_dt.replace(tzinfo=ist_tz)
    utc_dt = ist_aware.astimezone(timezone.utc)
    return int(utc_dt.timestamp())

def load_leads_from_excel(path, sheet_name=0):
    df = pd.read_excel(path, sheet_name=sheet_name, dtype=str)
    df = df.fillna("")

    # Fix date formatting for last_email_sent (pandas otherwise stringifies
    # it as "2026-06-10 00:00:00" instead of a clean "6/10/2026")
    if "last_email_sent" in df.columns:
        df["last_email_sent"] = (
            pd.to_datetime(df["last_email_sent"], errors="coerce")
            .dt.strftime("%#m/%#d/%Y")  # Windows-style stripped zero-padding
            .fillna("")
        )

    leads = []
    skipped = 0
    for _, row in df.iterrows():
        phone = str(row.get(PHONE_COLUMN, "")).strip()
        if not phone:
            skipped += 1
            continue

        # Derive first_name from "Full Name" column (only send the first token)
        full_name = str(row.get("Full Name", "")).strip()
        first_name = full_name.split(" ")[0] if full_name else ""

        dynamic_vars = {
            var_name: str(row[col]).strip()
            for col, var_name in DYNAMIC_VAR_COLUMNS.items()
            if col in row
        }
        dynamic_vars["first_name"] = first_name

        leads.append({
            "phone_number": phone,
            "conversation_initiation_client_data": {
                "dynamic_variables": dynamic_vars
            }
        })

    if skipped:
        print(f"Skipped {skipped} row(s) with no phone number")
    return leads


# def trigger_batch_campaign(lead_list, call_name=CALL_NAME):
#     url = "https://api.elevenlabs.io/v1/convai/batch-calling/submit"
#     headers = {"xi-api-key": API_KEY, "Content-Type": "application/json"}

#     payload = {
#         "call_name": call_name,
#         "agent_id": AGENT_ID,
#         "agent_phone_number_id": PHONE_NUMBER_ID,
#         "recipients": lead_list,
#         "target_concurrency_limit": CONCURRENCY,
#     }

#     response = requests.post(url, json=payload, headers=headers)
#     if response.status_code == 200:
#         print("Batch ID:", response.json().get("id"))
#     else:
#         print(f"Error [{response.status_code}]: {response.text}")


def trigger_batch_campaign(lead_list, call_name=CALL_NAME):
    url = "https://api.elevenlabs.io/v1/convai/batch-calling/submit"
    headers = {"xi-api-key": API_KEY, "Content-Type": "application/json"}
 
    payload = {
        "call_name": call_name,
        "agent_id": AGENT_ID,
        "agent_phone_number_id": PHONE_NUMBER_ID,
        "recipients": lead_list,
        "target_concurrency_limit": CONCURRENCY,
    }
 
    if SCHEDULE_CALL:
        scheduled_unix = get_scheduled_time_unix()
        payload["scheduled_time_unix"] = scheduled_unix
        print(f"Scheduling batch for {SCHEDULE_HOUR_IST:02d}:{SCHEDULE_MINUTE_IST:02d} IST "
              f"on {SCHEDULE_YEAR}-{SCHEDULE_MONTH:02d}-{SCHEDULE_DAY:02d} "
              f"(unix: {scheduled_unix})")
 
    response = requests.post(url, json=payload, headers=headers)
    if response.status_code == 200:
        print("Batch ID:", response.json().get("id"))
    else:
        print(f"Error [{response.status_code}]: {response.text}")


if __name__ == "__main__":
    leads = load_leads_from_excel(EXCEL_PATH, SHEET_NAME)
    print(f"Loaded {len(leads)} leads from {EXCEL_PATH}")

    if not leads:
        print("No valid leads found — check EXCEL_PATH and PHONE_COLUMN before submitting.")
    else:
        trigger_batch_campaign(leads)