# Sales Intelligence Dashboard (frontend)

React + Vite + TypeScript dashboard for the `sales_call_agent` backend. Modeled on `../ai_calling_dashboard_v2.html` (the static mockup), but every number is fetched live from the API instead of a hardcoded JSON blob.

Stack: Ant Design (layout, filters, tables) + Recharts (charts).

## Setup

```bash
cd frontend
npm install
copy .env .env   # already present; edit VITE_API_BASE_URL if the backend runs elsewhere
npm run dev
```

Requires the backend running (see `../backend/README.md`) — the dev server proxies nothing itself; it calls `VITE_API_BASE_URL` directly, so the backend's CORS_ORIGINS must include `http://localhost:5173` (it does by default).

## Structure

```
src/
├── api/dashboardApi.ts    # typed fetch wrappers for /dashboard/* and /calls
├── types/dashboard.ts     # mirrors the backend's Pydantic response schemas
├── components/            # one component per chart/table/KPI grid/filter bar
├── pages/Dashboard.tsx    # composes everything into the 5 sections + filter bar
└── App.tsx, main.tsx
```

## What's live vs. what the reference mockup had to fake

- **Cost figures** (`CostSummaryCard`, the two cost KPIs) are a real aggregate over every call in the current filter set (`calls.cost_fiat`), not the reference's single hardcoded sample transcript.
- **Region** is derived from each call's phone number (`phonenumbers` library, backend-side) rather than being a "pending — needs field" placeholder.
- **Sales owner** filter exists and is wired end-to-end, but will show no options until that data is populated upstream (there's no source for it yet — see `backend/app/models/lead.py`'s `sales_owner` column comment).
- **Attempt #** filter is computed via a SQL window function over `calls.phone_number` ordered by call time — no per-attempt logging existed before this dashboard.

## CSV export

Client-side only — clicking "Export CSV" fetches up to 5,000 rows matching the current filters from `/calls` and downloads them as a CSV in the browser. No dedicated export endpoint on the backend.
