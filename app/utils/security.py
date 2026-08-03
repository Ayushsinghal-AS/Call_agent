import hashlib
import hmac
import time

SIGNATURE_HEADER = "ElevenLabs-Signature"


class WebhookSignatureError(Exception):
    pass


def verify_elevenlabs_signature(raw_body: bytes, signature_header: str | None, secret: str, tolerance_secs: int) -> None:
    """Verify ElevenLabs' webhook HMAC signature.

    ElevenLabs sends `ElevenLabs-Signature: t=<unix_ts>,v0=<hex_hmac>` where the
    hmac is SHA256("{ts}.{raw_body}", key=secret). Raises WebhookSignatureError
    on any mismatch, missing header, or a timestamp outside `tolerance_secs`
    (replay protection). Caller decides what HTTP status that becomes.
    """
    if not signature_header:
        raise WebhookSignatureError("Missing signature header")

    parts = dict(item.split("=", 1) for item in signature_header.split(",") if "=" in item)
    timestamp = parts.get("t")
    signature = parts.get("v0")
    if not timestamp or not signature:
        raise WebhookSignatureError("Malformed signature header")

    try:
        ts_int = int(timestamp)
    except ValueError as exc:
        raise WebhookSignatureError("Non-numeric timestamp in signature header") from exc

    if abs(time.time() - ts_int) > tolerance_secs:
        raise WebhookSignatureError("Signature timestamp outside tolerance window")

    signed_payload = f"{timestamp}.{raw_body.decode('utf-8')}".encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()

    if not hmac.compare_digest(expected, signature):
        raise WebhookSignatureError("Signature mismatch")
