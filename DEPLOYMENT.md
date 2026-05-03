# Deployment Guide

The repo is two services that deploy separately:

- **Backend** (FastAPI) → Render
- **Frontend** (Next.js) → Vercel

Database is already on Neon (cloud Postgres). Use the same `DATABASE_URL` from `.env` in production.

Deploy the backend FIRST, then the frontend (frontend needs to know the backend URL).

---

## 1. Backend on Render

The repo includes [`render.yaml`](./render.yaml) (a Render Blueprint), so you can deploy with a few clicks.

### Steps

1. Go to https://dashboard.render.com/ → **New +** → **Blueprint**.
2. Connect your GitHub account if you haven't, then pick `asfandyarsaeed1/Multi_Agent_HealthCare_Orchestration`.
3. Render reads `render.yaml`, names the service `medagent-backend`, sets Python 3.12, build command, start command, health check.
4. Click **Apply**. The service is created but the build will fail at startup until you provide the secrets in the next step.
5. Open the service → **Environment** tab. Set these (the Blueprint left them blank):

   | Variable | Value |
   |---|---|
   | `DATABASE_URL` | `postgresql://...neon.tech/...?sslmode=require` (your Neon connection string) |
   | `Qwen_API_KEY` | `sk-or-v1-...` (your OpenRouter API key) |
   | `JWT_SECRET` | 32-byte hex — `python -c "import secrets; print(secrets.token_hex(32))"` |
   | `DISCORD_BOT_TOKEN` | Your Discord bot token |
   | `ALLOWED_ORIGINS` | leave blank for now — set after Vercel deploy below |

   Non-secret defaults (`DB_SCHEMA`, `LLM_MODEL`, `TRIAGE_TIMEOUT_S`) come from the Blueprint.

6. Click **Manual Deploy** → **Deploy latest commit**. Wait ~3 min.
7. Once green, copy the URL (e.g. `https://medagent-backend.onrender.com`) and hit `/health` — should return `{"status":"MedAgent is running","version":"3.0.0"}`.

> ⚠️ Free tier sleeps after 15 min of no traffic, then takes ~30s to wake on the next request. The first patient submit after sleep will be slow.

---

## 2. Frontend on Vercel

The frontend is a standard Next.js 16 app. No `vercel.json` needed — Vercel auto-detects.

### Steps

1. Go to https://vercel.com/new → import `asfandyarsaeed1/Multi_Agent_HealthCare_Orchestration`.
2. **Important — set Root Directory**: in the import wizard, click **Edit** next to "Root Directory" and set it to `frontend`. (The repo is a monorepo; the Next.js app lives in `frontend/`.)
3. Vercel auto-detects: Framework = Next.js, Build Command = `next build`, Output = `.next`. Leave defaults.
4. Add the one required env var under **Environment Variables**:

   | Variable | Value | Environments |
   |---|---|---|
   | `NEXT_PUBLIC_API_URL` | `https://medagent-backend.onrender.com` (the URL from step 1.7) | Production, Preview, Development |

5. Click **Deploy**. Wait ~2 min.
6. Copy the deployed URL (e.g. `https://multi-agent-healthcare-orchestration.vercel.app`).

---

## 3. Wire CORS back to the backend

After Vercel gives you a URL, complete the loop:

1. Render dashboard → `medagent-backend` → **Environment**.
2. Set `ALLOWED_ORIGINS` to your Vercel URL (no trailing slash):

   ```
   ALLOWED_ORIGINS=https://multi-agent-healthcare-orchestration.vercel.app
   ```

   For multiple origins, separate with commas.
3. Render auto-restarts. Within ~30s the backend will accept browser requests from your Vercel app.

---

## 4. Verify end-to-end

Open `https://<your-vercel-app>.vercel.app/`:

- `/patient` → fill form, submit → "Get help now" should return a doctor card in 3-10s and you should see a Discord DM.
- `/doctor/login` → `ahmed.khan@medagent.test` / `demo1234` → lands on `/doctor/cases`.
- `/doctor/cases` → click any pending case → save remarks → table updates.

If patient submit hangs > 30s on the first try, the Render free tier is waking from sleep — second try is fast.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `Network Error` in browser console on form submit | CORS not set | Set `ALLOWED_ORIGINS` to your Vercel URL on Render |
| `HTTP 503` from `/api/...` | Render free tier waking up | Hit `/health` once to wake it, then retry |
| `triage LLM failed` in Render logs but case still saves | OpenRouter free model rate-limited; runner.py keyword fallback fired | Working as designed — paid OpenRouter key removes this |
| Doctor login 401 with correct password | `JWT_SECRET` differs between Render restarts (you didn't set it) | Set `JWT_SECRET` to a fixed hex string in Render env |
| Discord alert not delivered | Bot doesn't share a server with the doctor's Discord user | Invite the bot to a server the doctor is in |
