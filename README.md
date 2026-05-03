# Multi-Agent Healthcare Orchestration (MedAgent)

AI emergency-response orchestrator for home healthcare. A patient submits symptoms via a web form (or WhatsApp), the system classifies the emergency, finds the nearest available doctor by specialty + area, and fires a Discord alert to that doctor in real time.

Built for the HEC Hackathon 2026.

## Stack

| Layer | Tool |
|---|---|
| Agents | OpenAI Agents SDK + OpenRouter (free models) |
| Backend | FastAPI (Python 3.12, asyncpg) |
| Frontend | Next.js 16 + React 19 + Tailwind 4 |
| Database | Postgres (Neon) |
| Doctor alerts | Discord bot (DMs) |
| Auth | argon2 password hashing + JWT |
| Package manager | uv |

## Project layout

```
backend/    FastAPI gateway — /webhook, /api/patient/case, /api/doctor/*
medagent/   Agents + tools (triage, dispatch, send_alert, find_available_doctor, ...)
frontend/   Next.js app — /, /patient, /doctor/login, /doctor/cases
```

## Local dev

```bash
# 1. Copy .env.example → .env and fill in your keys
cp .env.example .env

# 2. Backend
uv sync
uv run uvicorn backend.main:app --reload --port 8000

# 3. Frontend (Docker — Node not required on host)
docker compose -f frontend/docker-compose.yml up --build
# Open http://127.0.0.1:3000
```

## Deployment

- **Backend** → Render (web service, Python 3.12, `uv sync && uv run uvicorn backend.main:app --host 0.0.0.0 --port $PORT`)
- **Frontend** → Vercel (project root: `frontend/`, Next.js preset)
- **Database** → Neon (already cloud-hosted)

Environment variables required in each platform's dashboard — see `.env.example`.

## Doctor demo accounts

All 5 share password `demo1234`:
- `ahmed.khan@medagent.test` — cardiology, F-7
- `sara.malik@medagent.test` — cardiology, G-9
- `bilal.ahmed@medagent.test` — trauma, F-8
- `ayesha.riaz@medagent.test` — neuro, I-8
- `imran.yusuf@medagent.test` — general, E-7

## Disclaimer

This system provides general first-aid guidance only and does not replace professional medical care. In a life-threatening emergency, call your local emergency number.
