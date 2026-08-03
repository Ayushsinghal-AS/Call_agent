import json
import os
from datetime import datetime
from fastapi import FastAPI, Request
import uvicorn

app = FastAPI()

# All webhook payloads land here, one file per event
PAYLOAD_DIR = "30 july calls - raw webhooks"
os.makedirs(PAYLOAD_DIR, exist_ok=True)


@app.post("/webhook")
async def handle_webhook(request: Request):
    payload = await request.json()

    # Try to pull a conversation_id so filenames are easy to trace back to a call.
    # Falls back to "unknown" if ElevenLabs ever sends a payload shaped differently.
    data = payload.get("data", {}) if isinstance(payload.get("data"), dict) else {}
    conversation_id = data.get("conversation_id") or payload.get("conversation_id") or "unknown"
    event_type = payload.get("type", "event")

    timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%S%f")
    filename = f"{conversation_id}__{event_type}__{timestamp}.json"
    filepath = os.path.join(PAYLOAD_DIR, filename)

    # Store the payload exactly as received, no transformation
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"Stored event: {event_type} (conversation_id={conversation_id}) -> {filename}")
    return {"status": "stored"}


if __name__ == "__main__":
    uvicorn.run(app, host="localhost", port=8000)