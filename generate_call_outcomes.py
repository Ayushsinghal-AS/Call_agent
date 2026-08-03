"""
Generate a Call Outcome Excel report from raw ElevenLabs webhook JSON payloads.

Usage:
    python generate_call_outcomes.py <input_folder> <output_xlsx_path>

Example:
    python generate_call_outcomes.py "14 july calls - raw webhooks" "14th_July_Call_Outcomes.xlsx"
"""

import json
import os
import sys
from datetime import datetime, timezone, timedelta

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

IST = timezone(timedelta(hours=5, minutes=30))

COLUMNS = [
    # Lead identity
    "Full Name", "first_name", "email", "title", "company_name", "industry",
    "phone_number", "Linkedin", "last_email_sent", "email_subject",
    # Call metadata
    "call_status", "call_date", "call_time", "call_duration_secs", "conversation_id",
    # Data collection results
    "call_outcome", "phone_picked_up", "meeting_booked", "meeting_date", "meeting_time",
    "email_confirmed", "corrected_email", "reschedule_requested", "reschedule_time",
    "lead_intent", "call_summary",
    # System-generated extras
    "transcript_summary", "call_summary_title", "call_successful",
    # Failure-only fields
    "failure_reason", "sip_response_code", "error_message",
    # Traceability
    "source_filename",
]


def load_payload(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        payload = json.load(f)
    # Some payloads arrive wrapped in a list
    if isinstance(payload, list):
        payload = payload[0] if payload else {}
    return payload


def dc_value(results, field_id):
    """Pull a value out of data_collection_results by field id, or None."""
    entry = results.get(field_id)
    if not isinstance(entry, dict):
        return None
    return entry.get("value")


def unix_to_ist(unix_ts):
    if unix_ts is None:
        return None, None
    dt_ist = datetime.fromtimestamp(unix_ts, tz=timezone.utc).astimezone(IST)
    return dt_ist.strftime("%d-%m-%Y"), dt_ist.strftime("%I:%M:%S %p")


def parse_post_call_transcription(payload, filename):
    data = payload.get("data", {})
    metadata = data.get("metadata", {}) if isinstance(data.get("metadata"), dict) else {}
    phone_call = metadata.get("phone_call", {}) if isinstance(metadata.get("phone_call"), dict) else {}
    analysis = data.get("analysis", {}) if isinstance(data.get("analysis"), dict) else {}
    dc_results = analysis.get("data_collection_results", {}) if isinstance(analysis.get("data_collection_results"), dict) else {}

    client_data = data.get("conversation_initiation_client_data", {}) if isinstance(data.get("conversation_initiation_client_data"), dict) else {}
    dyn_vars = client_data.get("dynamic_variables", {}) if isinstance(client_data.get("dynamic_variables"), dict) else {}

    phone_number = (
        data.get("user_id")
        or phone_call.get("external_number")
        or "unknown"
    )
    phone_number = str(phone_number).replace("+", "").replace(" ", "")

    call_date, call_time = unix_to_ist(payload.get("event_timestamp") or metadata.get("start_time_unix_secs"))

    row = {
        "Full Name": dyn_vars.get("Full Name"),
        "first_name": dyn_vars.get("first_name"),
        "email": dyn_vars.get("email"),
        "title": dyn_vars.get("title"),
        "company_name": dyn_vars.get("company_name"),
        "industry": dyn_vars.get("industry"),
        "phone_number": phone_number,
        "Linkedin": dyn_vars.get("Linkedin"),
        "last_email_sent": dyn_vars.get("last_email_sent"),
        "email_subject": dyn_vars.get("email_subject"),

        "call_status": "connected",
        "call_date": call_date,
        "call_time": call_time,
        "call_duration_secs": metadata.get("call_duration_secs"),
        "conversation_id": data.get("conversation_id") or dyn_vars.get("system__conversation_id"),

        "call_outcome": dc_value(dc_results, "call_outcome"),
        "phone_picked_up": dc_value(dc_results, "phone_picked_up"),
        "meeting_booked": dc_value(dc_results, "meeting_booked"),
        "meeting_date": dc_value(dc_results, "meeting_date"),
        "meeting_time": dc_value(dc_results, "meeting_time"),
        "email_confirmed": dc_value(dc_results, "email_confirmed"),
        "corrected_email": dc_value(dc_results, "corrected_email"),
        "reschedule_requested": dc_value(dc_results, "reschedule_requested"),
        "reschedule_time": dc_value(dc_results, "reschedule_time"),
        "lead_intent": dc_value(dc_results, "lead_intent"),
        "call_summary": dc_value(dc_results, "call_summary"),

        "transcript_summary": analysis.get("transcript_summary"),
        "call_summary_title": analysis.get("call_summary_title"),
        "call_successful": analysis.get("call_successful"),

        "failure_reason": None,
        "sip_response_code": None,
        "error_message": None,

        "source_filename": filename,
    }
    return row


def parse_call_initiation_failure(payload, filename):
    data = payload.get("data", {})
    metadata = data.get("metadata", {}) if isinstance(data.get("metadata"), dict) else {}
    body = metadata.get("body", {}) if isinstance(metadata.get("body"), dict) else {}
    phone_call = metadata.get("phone_call", {}) if isinstance(metadata.get("phone_call"), dict) else {}

    client_data = data.get("conversation_initiation_client_data", {}) if isinstance(data.get("conversation_initiation_client_data"), dict) else {}
    dyn_vars = client_data.get("dynamic_variables", {}) if isinstance(client_data.get("dynamic_variables"), dict) else {}

    phone_number = (
        data.get("user_id")
        or phone_call.get("external_number")
        or body.get("To")
        or body.get("Called")
        or "unknown"
    )
    phone_number = str(phone_number).replace("+", "").replace(" ", "")

    call_date, call_time = unix_to_ist(payload.get("event_timestamp"))

    row = {
        "Full Name": dyn_vars.get("Full Name"),
        "first_name": dyn_vars.get("first_name"),
        "email": dyn_vars.get("email"),
        "title": dyn_vars.get("title"),
        "company_name": dyn_vars.get("company_name"),
        "industry": dyn_vars.get("industry"),
        "phone_number": phone_number,
        "Linkedin": dyn_vars.get("Linkedin"),
        "last_email_sent": dyn_vars.get("last_email_sent"),
        "email_subject": dyn_vars.get("email_subject"),

        "call_status": "failed",
        "call_date": call_date,
        "call_time": call_time,
        "call_duration_secs": 0,
        "conversation_id": data.get("conversation_id"),

        "call_outcome": None,
        "phone_picked_up": None,
        "meeting_booked": None,
        "meeting_date": None,
        "meeting_time": None,
        "email_confirmed": None,
        "corrected_email": None,
        "reschedule_requested": None,
        "reschedule_time": None,
        "lead_intent": None,
        "call_summary": None,

        "transcript_summary": None,
        "call_summary_title": None,
        "call_successful": None,

        "failure_reason": data.get("failure_reason"),
        "sip_response_code": body.get("SipResponseCode"),
        "error_message": body.get("ErrorMessage"),

        "source_filename": filename,
    }
    return row


def build_rows(input_folder):
    rows = []
    for filename in sorted(os.listdir(input_folder)):
        if not filename.lower().endswith(".json"):
            continue
        filepath = os.path.join(input_folder, filename)
        try:
            payload = load_payload(filepath)
        except Exception as e:
            print(f"Skipping {filename}: could not parse JSON ({e})")
            continue

        event_type = payload.get("type", "unknown")
        if event_type == "post_call_transcription":
            rows.append(parse_post_call_transcription(payload, filename))
        elif event_type == "call_initiation_failure":
            rows.append(parse_call_initiation_failure(payload, filename))
        else:
            print(f"Skipping {filename}: unrecognized event type '{event_type}'")

    # Connected calls first, then failed. Within each group, sort by call_date/time.
    def sort_key(row):
        status_rank = 0 if row["call_status"] == "connected" else 1
        return (status_rank, row.get("call_date") or "", row.get("call_time") or "")

    rows.sort(key=sort_key)
    return rows


def write_excel(rows, output_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Call Outcomes"

    header_font = Font(name="Arial", bold=True, color="FFFFFFFF", size=11)
    header_fill = PatternFill(patternType="solid", fgColor="FF305496")
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    data_font = Font(name="Arial", size=11)

    for col_idx, col_name in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_align

    for row_idx, row in enumerate(rows, start=2):
        for col_idx, col_name in enumerate(COLUMNS, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=row.get(col_name))
            cell.font = data_font
            cell.alignment = Alignment(vertical="center", wrap_text=False)

    # Reasonable column widths
    widths = {
        "Full Name": 18, "first_name": 12, "email": 26, "title": 26, "company_name": 20,
        "industry": 18, "phone_number": 15, "Linkedin": 30, "last_email_sent": 14,
        "email_subject": 30, "call_status": 12, "call_date": 12, "call_time": 12,
        "call_duration_secs": 12, "conversation_id": 30, "call_outcome": 16,
        "phone_picked_up": 12, "meeting_booked": 12, "meeting_date": 14, "meeting_time": 12,
        "email_confirmed": 14, "corrected_email": 26, "reschedule_requested": 16,
        "reschedule_time": 14, "lead_intent": 16, "call_summary": 45,
        "transcript_summary": 45, "call_summary_title": 22, "call_successful": 14,
        "failure_reason": 16, "sip_response_code": 16, "error_message": 22,
        "source_filename": 45,
    }
    for col_idx, col_name in enumerate(COLUMNS, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = widths.get(col_name, 15)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLUMNS))}{len(rows) + 1}"

    wb.save(output_path)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python generate_call_outcomes.py <input_folder> <output_xlsx_path>")
        sys.exit(1)

    input_folder = sys.argv[1]
    output_path = sys.argv[2]

    rows = build_rows(input_folder)
    write_excel(rows, output_path)
    print(f"Wrote {len(rows)} rows to {output_path}")

