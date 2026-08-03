# Sales Call Batch Calling Webhook System

FastAPI + PostgreSQL backend that ingests ElevenLabs post-call webhooks for the sales team's outbound batch calling, stores both processed fields and the full raw payload, and supports uploading a lead list to trigger a new batch call.

Replaces the previous ad-hoc setup (`legacy/webhook.py`, `legacy/webhook_new_new.py`, `legacy/Batch_calling.py`, `legacy/generate_call_outcomes.py`), which wrote every event to a JSON file on disk with no database, validation, or idempotency. Kept only for reference.

This is the `backend/` half of the project — see [`../frontend/README.md`](../frontend/README.md) for the dashboard UI.

## Architecture

```
app/
├── main.py                # FastAPI app, router registration, startup DB check
├── core/                  # config (.env), database engine/session, logging
├── models/                # SQLAlchemy ORM: Lead, Batch, Call
├── schemas/                # Pydantic request/response + webhook envelope
├── services/
│   ├── webhook_parser.py       # routes a payload by `type`
│   ├── metadata_extractor.py   # payload -> clean dict (all the field extraction logic)
│   ├── database_service.py     # transactional orchestration for webhook ingestion
│   ├── batch_service.py        # lead file parsing + ElevenLabs batch-calling submit
│   └── lead_lookup_service.py  # inbound-call personalization lookup
├── repositories/           # raw DB queries/upserts (leads, batches, calls)
├── api/                    # webhook.py, inbound.py, batches.py, calls.py
└── utils/                  # phone normalization, webhook signature verification
alembic/                    # migrations (async-safe env.py)
scripts/backfill_from_files.py  # replays existing raw JSON folders into Postgres
schema.sql                  # hand-written DDL, source of truth for table structure
```

## 1. Prerequisites

- Python 3.11+
- A local PostgreSQL server (14+ recommended)

## 2. Setup

```bash
cd sales_call_agent/backend
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt

copy .env.example .env          # then fill in DATABASE_URL, ELEVENLABS_*, WEBHOOK_SECRET
```

## 3. Create the database

```bash
# Create an empty database (adjust user/host as needed)
createdb -U postgres sales_call_agent
```

Then create the tables using **either** approach:

**Option A — plain SQL (fastest to get started):**
```bash
psql -U postgres -d sales_call_agent -f schema.sql
```

**Option B — Alembic (recommended once you start evolving the schema):**
```bash
alembic upgrade head
```
If you already ran `schema.sql` by hand on a fresh database, tell Alembic the schema is already at revision 0001 instead of re-running it:
```bash
alembic stamp 0001
```

## 4. Run the server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Interactive API docs: http://localhost:8000/docs

## 5. Configure the webhook in ElevenLabs

Point the ElevenLabs post-call webhook at:
```
POST https://<your-host>/webhooks/call-status
```
For local testing, expose your local server with a tunnel (e.g. `ngrok http 8000`) and use the generated HTTPS URL. Set `WEBHOOK_SECRET` in `.env` to the signing secret ElevenLabs shows when you configure the webhook — the endpoint verifies the `ElevenLabs-Signature` header on every request when this is set (and logs a warning and skips verification when it isn't, for local dev only).

For inbound calls, point ElevenLabs' conversation-initiation webhook at:
```
POST https://<your-host>/webhooks/inbound-call
```

## 6. Backfill existing historical data (optional but recommended)

The project already has ~950 raw webhook JSON files across several `data/* july calls - raw webhooks/` folders from before this rebuild. Load them into Postgres with:

```bash
python -m scripts.backfill_from_files
```

Or point it at specific folders:
```bash
python -m scripts.backfill_from_files "data/14 july calls - raw webhooks" "data/20 july calls - raw webhooks"
```

## 7. Uploading a batch of leads

```bash
curl -X POST http://localhost:8000/batches/upload \
  -F "file=@leads.xlsx" \
  -F "call_name=August Prospect Call"
```

Expected columns in the uploaded `.xlsx`/`.csv` (matches the existing lead-list format):
`Full Name, first_name, email, title, company_name, industry, Linkedin, phone_number, last_email_sent, email_subject, Status`

Only `phone_number` is strictly required — everything else defaults to blank. Set `DRY_RUN_BATCH_CALLS=true` in `.env` to exercise this endpoint (leads get upserted, a batch row gets created) without actually placing calls or spending ElevenLabs credits.

## 8. Sample webhook payloads

**`post_call_transcription`** (call connected — includes voicemail, since voicemail is a data field, not a separate event type):
```json
{
  "type": "post_call_transcription",
  "event_timestamp": 1784050327,
  "data": {
    "agent_id": "agent_5201kwef0mjmebnt49nv84z47mge",
    "conversation_id": "conv_0101kxgtxa00emr9yhh5kfhz2vzz",
    "user_id": "+19135143183",
    "status": "done",
    "metadata": {
      "start_time_unix_secs": 1784050296,
      "call_duration_secs": 22,
      "cost": 253,
      "termination_reason": "voicemail_detection tool was called.",
      "phone_call": { "direction": "outbound", "external_number": "+19135143183", "call_sid": "CAb31..." },
      "batch_call": { "batch_call_id": "btcal_3501kxgq9tsbfwk9rhgyrxgz43rv" },
      "features_usage": { "voicemail_detection": { "enabled": true, "used": true } }
    },
    "analysis": {
      "call_successful": "success",
      "data_collection_results": {
        "call_outcome": { "value": "voicemail" },
        "meeting_booked": { "value": false }
      }
    },
    "conversation_initiation_client_data": {
      "dynamic_variables": { "Full Name": "Chris Castro", "company_name": "CUMULUS MEDIA", "email": "..." }
    }
  }
}
```

**`call_initiation_failure`** (Twilio never bridged the call):
```json
{
  "type": "call_initiation_failure",
  "event_timestamp": 1784051290,
  "data": {
    "conversation_id": "conv_0001kxgvwe4kfy68zdahbbjmnwx3",
    "user_id": "+14797553189",
    "failure_reason": "unknown",
    "batch_call_id": "btcal_3501kxgq9tsbfwk9rhgyrxgz43rv",
    "metadata": {
      "body": { "CallStatus": "failed", "SipResponseCode": "404", "ErrorMessage": "invalid phone number " }
    }
  }
}
```

## 9. Sample API requests

```bash
# Send a real sample payload through the webhook
curl -X POST http://localhost:8000/webhooks/call-status \
  -H "Content-Type: application/json" \
  --data @"data/14 july calls - raw webhooks/conv_0101kxgtxa00emr9yhh5kfhz2vzz__post_call_transcription__20260714T173207707606.json"

# List the most recent calls
curl http://localhost:8000/calls?limit=10

# Fetch one call by conversation_id
curl http://localhost:8000/calls/conv_0101kxgtxa00emr9yhh5kfhz2vzz

# Fetch a batch by its ElevenLabs batch_call_id
curl http://localhost:8000/batches/btcal_3501kxgq9tsbfwk9rhgyrxgz43rv

# Inbound-call personalization lookup
curl -X POST http://localhost:8000/webhooks/inbound-call \
  -H "Content-Type: application/json" \
  -d '{"caller_id": "+19135143183"}'
```

## Call outcome model

Two orthogonal signals are stored per call:

- `event_type` / `call_connected` — whether Twilio ever bridged the call (`post_call_transcription` vs `call_initiation_failure`)
- `outcome` — a normalized label regardless of connection state: `voicemail`, `booked`, `declined`, `rescheduled`, `dnc_requested`, `no_answer_conversation`, `undetermined` (from the LLM's `call_outcome` classification on connected calls), or `busy` / `no_answer` / `invalid_number` / `unknown_failure` / etc. (derived from Twilio's failure reason / SIP response code on failed calls)
- `voicemail_detected` is set independently from ElevenLabs' `features_usage.voicemail_detection.used` flag as a cross-check against the LLM-classified `outcome`

The full original webhook body is always kept in `calls.raw_payload` (JSONB), so nothing is ever lost even if the extraction logic above has a gap.

## Security notes

- The ElevenLabs API key was previously hardcoded in `Batch_calling.py`. It has been moved to `.env` (`ELEVENLABS_API_KEY`) — **rotate that key in the ElevenLabs dashboard**, since it was sitting in plaintext in a script.
- Webhook signature verification is enforced whenever `WEBHOOK_SECRET` is set; without it, the endpoint accepts unsigned requests and logs a warning on every call. Never leave it unset in production.
- Idempotency: both `leads.phone_number` and `calls.conversation_id` are unique; re-delivering the same webhook (ElevenLabs retries on non-2xx responses) updates the existing row instead of creating a duplicate.
