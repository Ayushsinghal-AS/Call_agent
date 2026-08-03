import re


def clean_phone(raw: str | None) -> str:
    """Strip everything except a leading + and digits. Used as the canonical
    storage form for phone_number columns (matches what ElevenLabs echoes
    back in webhooks, e.g. "+19135143183")."""
    if not raw:
        return ""
    raw = str(raw).strip()
    sign = "+" if raw.startswith("+") else ""
    digits = re.sub(r"\D", "", raw)
    return f"{sign}{digits}"


def normalize_phone_last10(raw: str | None) -> str:
    """Keep only the last 10 digits, so +91XXXXXXXXXX, 91XXXXXXXXXX, and
    XXXXXXXXXX all match the same lead. Used for inbound-call lookups where
    the caller ID format can't be trusted to match the stored format exactly."""
    digits = re.sub(r"\D", "", str(raw or ""))
    return digits[-10:] if len(digits) >= 10 else digits
