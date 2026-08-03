"""Pure functions that turn a raw ElevenLabs webhook payload (as a dict) into
plain dicts ready for DB insertion. No I/O, no side effects — everything here
is unit-testable in isolation and never raises on missing/malformed fields;
it degrades to None instead (mirrors the safety pattern already used in the
legacy generate_call_outcomes.py script this replaces).
"""

from datetime import datetime, timedelta, timezone
from typing import Any

from app.utils.phone import clean_phone

# Maps ElevenLabs' `failure_reason` (from call_initiation_failure events) to a
# normalized outcome bucket. "unknown" falls through to SIP-code-based mapping
# below, since ElevenLabs itself doesn't always know why Twilio failed the call.
FAILURE_REASON_OUTCOME_MAP = {
    "no-answer": "no_answer",
    "busy": "busy",
}

# Twilio SIP response codes seen in real call_initiation_failure payloads,
# used as a fallback when failure_reason is "unknown".
SIP_CODE_OUTCOME_MAP = {
    "404": "invalid_number",
    "480": "no_answer",
    "486": "busy",
    "487": "call_cancelled",
    "603": "declined_by_carrier",
    "604": "invalid_number",
    "611": "unknown_failure",
    "500": "carrier_server_error",
}


def dc_value(results: dict, field_id: str) -> Any:
    """Pull a value out of analysis.data_collection_results by field id."""
    entry = results.get(field_id)
    if not isinstance(entry, dict):
        return None
    return entry.get("value")


def normalize_outcome_label(value: str | None) -> str | None:
    if not value or not isinstance(value, str):
        return None
    return value.strip().lower().replace(" ", "_").replace("-", "_")


def unix_to_datetime(unix_ts: int | float | None) -> datetime | None:
    if unix_ts is None:
        return None
    try:
        return datetime.fromtimestamp(unix_ts, tz=timezone.utc)
    except (ValueError, OSError, TypeError):
        return None


def extract_dynamic_variables(data: dict) -> dict:
    client_data = data.get("conversation_initiation_client_data")
    if not isinstance(client_data, dict):
        return {}
    dyn_vars = client_data.get("dynamic_variables")
    return dyn_vars if isinstance(dyn_vars, dict) else {}


def extract_lead_fields(dyn_vars: dict, phone_number: str) -> dict | None:
    """Builds the upsert payload for the `leads` table from the dynamic
    variables ElevenLabs echoes back (these originated from our own batch
    upload, so they're already in our canonical column names)."""
    if not phone_number:
        return None

    last_email_sent_raw = dyn_vars.get("last_email_sent")
    last_email_sent = None
    if last_email_sent_raw:
        try:
            last_email_sent = datetime.strptime(str(last_email_sent_raw).strip(), "%m/%d/%Y").date()
        except ValueError:
            last_email_sent = None

    return {
        "phone_number": phone_number,
        "full_name": dyn_vars.get("Full Name") or None,
        "first_name": dyn_vars.get("first_name") or None,
        "email": dyn_vars.get("email") or None,
        "title": dyn_vars.get("title") or None,
        "company_name": dyn_vars.get("company_name") or None,
        "industry": dyn_vars.get("industry") or None,
        "linkedin": dyn_vars.get("Linkedin") or None,
        "last_email_sent": last_email_sent,
        "email_subject": dyn_vars.get("email_subject") or None,
        "status": dyn_vars.get("Status") or None,
    }


def extract_post_call_transcription(payload: dict) -> dict:
    data = payload.get("data", {}) if isinstance(payload.get("data"), dict) else {}
    metadata = data.get("metadata", {}) if isinstance(data.get("metadata"), dict) else {}
    phone_call = metadata.get("phone_call", {}) if isinstance(metadata.get("phone_call"), dict) else {}
    batch_call = metadata.get("batch_call", {}) if isinstance(metadata.get("batch_call"), dict) else {}
    features_usage = metadata.get("features_usage", {}) if isinstance(metadata.get("features_usage"), dict) else {}
    voicemail_feature = (
        features_usage.get("voicemail_detection", {})
        if isinstance(features_usage.get("voicemail_detection"), dict)
        else {}
    )
    analysis = data.get("analysis", {}) if isinstance(data.get("analysis"), dict) else {}
    dc_results = (
        analysis.get("data_collection_results", {})
        if isinstance(analysis.get("data_collection_results"), dict)
        else {}
    )

    phone_number = clean_phone(data.get("user_id") or phone_call.get("external_number"))

    call_duration_secs = metadata.get("call_duration_secs")
    start_time = unix_to_datetime(metadata.get("start_time_unix_secs"))
    end_time = (
        start_time + timedelta(seconds=call_duration_secs)
        if start_time is not None and isinstance(call_duration_secs, (int, float))
        else None
    )

    raw_call_outcome = dc_value(dc_results, "call_outcome")
    outcome = normalize_outcome_label(raw_call_outcome) or "undetermined"
    voicemail_detected = bool(voicemail_feature.get("used")) or outcome == "voicemail"

    call_fields = {
        "conversation_id": data.get("conversation_id"),
        "event_type": "post_call_transcription",
        "call_connected": True,
        "agent_id": data.get("agent_id"),
        "agent_name": data.get("agent_name"),
        "phone_number": phone_number,
        "direction": phone_call.get("direction"),
        "call_sid": phone_call.get("call_sid"),
        "status": data.get("status"),
        "call_successful": analysis.get("call_successful"),
        "outcome": outcome,
        "voicemail_detected": voicemail_detected,
        "call_duration_secs": call_duration_secs,
        "start_time": start_time,
        "end_time": end_time,
        "cost_credits": metadata.get("cost"),
        "cost_fiat": metadata.get("cost_fiat"),
        "termination_reason": metadata.get("termination_reason"),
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
        "failure_reason": None,
        "sip_response_code": None,
        "twilio_error_code": None,
        "error_message": None,
        "raw_payload": payload,
    }

    dyn_vars = extract_dynamic_variables(data)
    lead_fields = extract_lead_fields(dyn_vars, phone_number)
    batch_call_id = batch_call.get("batch_call_id")

    return {"call": call_fields, "lead": lead_fields, "batch_call_id": batch_call_id}


def extract_call_initiation_failure(payload: dict) -> dict:
    data = payload.get("data", {}) if isinstance(payload.get("data"), dict) else {}
    metadata = data.get("metadata", {}) if isinstance(data.get("metadata"), dict) else {}
    body = metadata.get("body", {}) if isinstance(metadata.get("body"), dict) else {}
    phone_call = metadata.get("phone_call", {}) if isinstance(metadata.get("phone_call"), dict) else {}

    phone_number = clean_phone(
        data.get("user_id") or phone_call.get("external_number") or body.get("To") or body.get("Called")
    )

    failure_reason = data.get("failure_reason")
    sip_code = body.get("SipResponseCode")

    outcome = FAILURE_REASON_OUTCOME_MAP.get(failure_reason)
    if outcome is None:
        outcome = SIP_CODE_OUTCOME_MAP.get(sip_code, "unknown_failure")

    call_fields = {
        "conversation_id": data.get("conversation_id"),
        "event_type": "call_initiation_failure",
        "call_connected": False,
        "agent_id": data.get("agent_id"),
        "agent_name": data.get("agent_name"),
        "phone_number": phone_number,
        "direction": None,
        "call_sid": body.get("CallSid"),
        "status": body.get("CallStatus"),
        "call_successful": None,
        "outcome": outcome,
        "voicemail_detected": False,
        "call_duration_secs": 0,
        "start_time": unix_to_datetime(payload.get("event_timestamp")),
        "end_time": unix_to_datetime(payload.get("event_timestamp")),
        "cost_credits": None,
        "cost_fiat": None,
        "termination_reason": None,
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
        "failure_reason": failure_reason,
        "sip_response_code": sip_code,
        "twilio_error_code": body.get("ErrorCode"),
        "error_message": body.get("ErrorMessage"),
        "raw_payload": payload,
    }

    dyn_vars = extract_dynamic_variables(data)
    lead_fields = extract_lead_fields(dyn_vars, phone_number)
    batch_call_id = data.get("batch_call_id")

    return {"call": call_fields, "lead": lead_fields, "batch_call_id": batch_call_id}
