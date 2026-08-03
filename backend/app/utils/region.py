import phonenumbers

# ISO alpha-2 -> a friendlier label for the small set of countries this
# sales team actually calls into. Falls back to the raw ISO code for
# anything not listed here rather than guessing a name.
_REGION_LABELS = {
    "US": "United States",
    "AU": "Australia",
    "GB": "United Kingdom",
    "CA": "Canada",
    "IN": "India",
}


def derive_region(phone_number: str | None) -> str | None:
    """Best-effort country derived from an E.164-ish phone number
    (e.g. "+19135143183" -> "United States"). Returns None if the number
    can't be parsed -- never raises, since this runs over historical data
    that isn't guaranteed to be perfectly formatted."""
    if not phone_number:
        return None
    try:
        parsed = phonenumbers.parse(phone_number, None)
    except phonenumbers.NumberParseException:
        return None

    region_code = phonenumbers.region_code_for_number(parsed)
    if not region_code:
        return None
    return _REGION_LABELS.get(region_code, region_code)
