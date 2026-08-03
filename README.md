# Sales Call Agent — AI Voice Calling Platform

Two parts, run independently:

- [`backend/`](backend/README.md) — FastAPI + PostgreSQL. Ingests ElevenLabs post-call webhooks, stores processed + raw call data, supports batch outbound calling and inbound-call personalization, and serves the dashboard API.
- [`frontend/`](frontend/README.md) — React + Vite dashboard (Ant Design + Recharts) that visualizes the data the backend collects: KPIs, funnel, industry/account breakdowns, and a filterable lead-level table.

`ai_calling_dashboard_v2.html` is the static reference mockup the live dashboard is modeled on — kept for design reference only, not part of the running app.

## Quick start

```bash
# Terminal 1 — backend
cd backend
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # fill in DATABASE_URL, ELEVENLABS_*, WEBHOOK_SECRET
alembic upgrade head     # or: psql -f schema.sql
uvicorn app.main:app --reload --port 8000

# Terminal 2 — frontend
cd frontend
npm install
npm run dev
```

See each folder's README for full setup, environment variables, and API details.
