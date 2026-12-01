# Vidhwan Platform & Standalone Tutor Engine — Cloud Hosting, Tunneling & Configuration Guide

This guide explains how to keep **Vidhwan** ([`Vidwan-Lab-Project`](.)) and **Tutor Engine** (`/data/Projects/tutorengine`) in their **separate repositories**, host the Vidhwan frontend and backend online on separate cloud platforms with a managed PostgreSQL database, run `tutor-engine` locally (natively or via Docker) behind `ngrok` or `zrok`, run all 3 servers locally for development, and modify AI models, speech pipelines, guardrails, and runtime settings.

---

## 1. System Architecture & Request Flow

```text
  ┌─────────────────────────┐
  │     User Browser        │
  └───────────┬─────────────┘
              │ HTTPS
              ▼
  ┌──────────────────────────────────────────────────────────┐
  │ Cloud Frontend (Vercel / Netlify) — Vidwan `frontend/`   │
  │  • Next.js 16 UI + App Router                            │
  │  • `/api/auth/*` & `/api/mail/*` → calls BACKEND_API_BASE│
  │    server-side and dispatches OTP email via SMTP         │
  │  • All other `/api/*` & `/audio/*` → browser calls       │
  │    NEXT_PUBLIC_API_BASE directly (bypasses proxy timeout)│
  └───────────┬───────────────────────────────┬──────────────┘
              │ Server-side Auth              │ Direct Browser CORS
              ▼                               ▼
  ┌──────────────────────────────────────────────────────────┐
  │ Cloud Backend (Railway / Render / Fly.io / Cloud Run)    │
  │ — Vidwan `backend/` (FastAPI)                            │
  │  • PostgreSQL persistence & RLS                          │
  │  • Code sandbox, ATS resume scan, readiness, plans       │
  │  • Coding Tutor & Interview Prep DB context orchestration│
  └───┬──────────────────────────────────────────┬───────────┘
      │ PostgreSQL TLS (`sslmode=require`)       │ HTTPS + `X-Internal-API-Key`
      │                                          │ + `ngrok-skip-browser-warning`
      ▼                                          │ + `skip_zrok_interstitial`
  ┌──────────────────────────┐                   ▼
  │ Cloud PostgreSQL (Neon)  │     ┌─────────────────────────────┐
  │  • `DATABASE_URL` (pool) │     │ HTTPS Tunnel (ngrok / zrok) │
  │  • `DATABASE_URL_DIRECT` │     └──────────────┬──────────────┘
  └──────────────────────────┘                    │ http://127.0.0.1:8001
                                                  ▼
                                   ┌──────────────────────────────────────┐
                                   │ Your Local Machine — `tutorengine/`   │
                                   │  • Native `.venv` OR Docker Compose  │
                                   │  • Ollama (`qwen2.5:3b`) / Gemini    │
                                   │  • Faster-Whisper STT & Kokoro TTS   │
                                   │  • `skills/*/skill.md`, `policy.md`, │
                                   │    `examples.yaml`, global policies  │
                                   └──────────────────────────────────────┘
```

### Why `/api/auth/*` and `/api/tutor/*` route differently in production
- **`/api/auth/*` and `/api/mail/*`** stay on the Next.js frontend server (`resolveBackendUrl()` in `frontend/lib/apiRequest.js` leaves them relative) so Next.js can call `BACKEND_API_BASE` and dispatch OTP emails via `frontend/lib/mailBot.js`.
- **All other `/api/*`, `/audio/*`, and signed `/api/resume/*/download` URLs** go **directly from the browser to `NEXT_PUBLIC_API_BASE`** when `NEXT_PUBLIC_API_BASE` is set. This prevents Vercel's serverless/edge proxy timeouts (10s–60s) from cutting off local CPU Ollama requests (`tutor-engine` allows up to 300s).
- When `NEXT_PUBLIC_API_BASE` is left empty (local dev), `frontend/next.config.mjs` rewrites `/api/:path*` and `/audio/:path*` to `BACKEND_API_BASE` (`http://127.0.0.1:8000`) with `proxyTimeout: 300000`.

---

## 2. Database Setup (Neon Cloud PostgreSQL or Local Docker)

### Option A — Cloud PostgreSQL on Neon (Recommended for Online Hosting)
1. Create a project on [Neon](https://neon.tech) and copy **both** connection strings from the dashboard:
   - **`DATABASE_URL`**: Choose the **Pooled** connection string (`-pooler` hostname), ending with `?sslmode=require`. Used for fast runtime API queries (`backend/services/db.py`).
   - **`DATABASE_URL_DIRECT`**: Choose the **Direct (Unpooled)** connection string (no `-pooler`), ending with `?sslmode=require`.
2. Example format:
   ```env
   DATABASE_URL=postgresql://neondb_owner:PASSWORD@ep-cool-rain-123456-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require
   DATABASE_URL_DIRECT=postgresql://neondb_owner:PASSWORD@ep-cool-rain-123456.ap-southeast-1.aws.neon.tech/neondb?sslmode=require
   ```
3. **Automatic Schema & Seeding**: Set `AUTO_SEED_ON_STARTUP=true` on the backend. On first boot, `backend/main.py` (`_ensure_database_initialized`) executes `backend/schema.sql` and seeds all packs automatically (idempotently).
   - To seed manually from your laptop before deploy:
     ```bash
     cd /data/Projects/vidhwan/Vidwan-Lab-Project/backend
     DATABASE_URL="postgresql://..." DATABASE_URL_DIRECT="postgresql://..." .venv/bin/python seed.py
     ```

### Option B — Local Docker PostgreSQL
1. Start the bundled Postgres 16 container from `Vidwan-Lab-Project/`:
   ```bash
   cd /data/Projects/vidhwan/Vidwan-Lab-Project
   docker compose up -d db
   ```
2. Put these URLs in `backend/.env` (`db` maps container `5432` → host `127.0.0.1:5433`):
   ```env
   DATABASE_URL=postgresql://postgres:postgres@127.0.0.1:5433/vidhwan?sslmode=disable
   DATABASE_URL_DIRECT=postgresql://postgres:postgres@127.0.0.1:5433/vidhwan?sslmode=disable
   ```

---

## 3. Hosting the Vidhwan Backend Online (`Vidwan-Lab-Project/backend`)

### Recommended Hosts
- **Railway**, **Fly.io**, or **Google Cloud Run** (or **Render** paid plan) — recommended because free hobby tiers on some PaaS hosts sleep after inactivity or enforce short HTTP request timeouts (<60s) during CPU-based Ollama inference.

### Build & Run Configuration
- **Git Repo**: `Shiyapt/Vidwan-Lab-Project` (branch `perfect`)
- **Root Directory**: `backend`
- **Deploy Method**:
  - **Docker** (recommended): Uses `backend/Dockerfile` (`CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]`, honoring cloud-injected `$PORT`).
  - **Python Buildpack**:
    - Install command: `pip install -r requirements.txt`
    - Start command: `uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}`
- **Health check path**: `/api/health`

### Required & Optional Backend Environment Variables

| Variable | Example / Value | Purpose |
|---|---|---|
| `DATABASE_URL` | `postgresql://...@...-pooler.neon.tech/neondb?sslmode=require` | Runtime pooled Postgres connection |
| `DATABASE_URL_DIRECT` | `postgresql://...@....neon.tech/neondb?sslmode=require` | Direct Postgres connection |
| `AUTH_SHA_SECRET` | `$(openssl rand -hex 32)` | HMAC/SHA secret for user keys & signed resume download tokens |
| `AUTO_SEED_ON_STARTUP` | `true` | Auto-creates schema & seeds all question/problem packs on startup |
| `CORS_ORIGINS` | `https://vidhwan-app.vercel.app` | Comma-separated exact frontend origin(s), no trailing slash |
| `CORS_ORIGIN_REGEX` | `^https://vidhwan-app-.*\.vercel\.app$` | Optional regex for Vercel/Netlify preview deploy URLs |
| `TUTOR_ENGINE_URL` | `https://your-static.ngrok-free.app` | Public tunnel URL (or remote HTTPS URL) of `tutor-engine` |
| `TUTOR_ENGINE_API_KEY` | `<strong-shared-secret>` | Must match `INTERNAL_API_KEY` on your `tutor-engine` (`X-Internal-API-Key`) |
| `TUTOR_ENGINE_AI_PROVIDER` | `auto` | Default provider for `tutor-engine`: `auto`, `ollama`, or `gemini` |
| `TUTOR_ENGINE_TIMEOUT_S` | `300` | Read timeout in seconds for AI turns |
| `ONLINECOMPILER_API_KEY` | *(optional)* | Enables remote sandbox execution (`onlinecompiler.io`) when compilers aren't local |
| `GEMINI_API_KEY` | *(optional)* | Direct Gemini fallback on Vidhwan backend if your local `tutor-engine` is offline |
| `OPENROUTER_API_KEY` | *(optional)* | Direct OpenRouter fallback on Vidhwan backend |
| `SARVAM_API_KEY` | *(optional)* | Enables Sarvam AI translation/STT/TTS endpoints |

> **Important:** `Vidwan-Lab-Project/backend` stores uploaded PDF resumes in `private_uploads/` and cached audio in `audio_cache/`. On ephemeral container filesystems, uploaded PDFs clear on redeploy unless you attach a persistent volume at `/app/private_uploads`.

---

## 4. Hosting the Vidhwan Frontend Online (`Vidwan-Lab-Project/frontend`)

### Deploy on Vercel or Netlify
- **Git Repo**: `Shiyapt/Vidhwan-Lab-Project` (branch `perfect`)
- **Framework Preset**: Next.js (`next` `16.4.6`)
- **Root Directory**: `frontend`
- **Install Command**: `npm install`
- **Build Command**: `npm run build`
- **Node.js Version**: 20 LTS or 22 LTS

### Required & Optional Frontend Environment Variables

| Variable | Example / Value | Purpose |
|---|---|---|
| `BACKEND_API_BASE` | `https://vidhwan-backend.onrender.com` | Server-side backend URL used by Next.js `/api/auth/*` handlers and rewrites |
| `NEXT_PUBLIC_API_BASE` | `https://vidhwan-backend.onrender.com` | Browser-side backend URL used directly by `apiRequest()`, audio playback, and resume download links (must have no trailing slash) |
| `NEXT_PUBLIC_USE_MOCK_FALLBACK` | `false` | Disables silent mock fallback so real backend errors show clearly in production |
| `SMTP_HOST` | `smtp.gmail.com` | Optional SMTP host for sending OTP emails (`frontend/lib/mailBot.js`) |
| `SMTP_PORT` | `587` | `587` (STARTTLS) or `465` (SSL) |
| `SMTP_USER` | `you@gmail.com` | Optional SMTP username |
| `SMTP_PASS` | `<app-password>` | Optional SMTP password / Gmail App Password |
| `SMTP_FROM` | `"Vidhwan AI Coaching" <you@gmail.com>` | Optional Sender address |

*(If `SMTP_USER` / `SMTP_PASS` are unset, OTP login/registration still works and returns a `dev_otp_hint` for testing.)*

> After setting `BACKEND_API_BASE` and `NEXT_PUBLIC_API_BASE` in Vercel/Netlify, trigger a **redeploy** because `NEXT_PUBLIC_*` variables are inlined into the browser bundle at build time.
> Also copy your live frontend URL (e.g. `https://vidhwan-app.vercel.app`) back into the backend's `CORS_ORIGINS` setting!

---

## 5. Running `tutor-engine` Locally (Native Python OR Docker)

Keep `tutor-engine` (`/data/Projects/tutorengine`) separate from `Vidwan-Lab-Project`. Always set **`SERVE_DEMO_UI=false`** and a strong **`INTERNAL_API_KEY`** whenever exposing it through a tunnel, and keep **`1` Uvicorn worker** (`tutor-engine` stores active session conversations in RAM).

Generate a shared secret first:
```bash
openssl rand -hex 32
```
Use this exact value for **both** `INTERNAL_API_KEY` (in `/data/Projects/tutorengine/.env`) and `TUTOR_ENGINE_API_KEY` (on the cloud Vidhwan backend).

### Option A — Run `tutor-engine` Natively (`.venv`)

1. Ensure Ollama is installed, running on `127.0.0.1:11434`, and has the model pulled:
   ```bash
   ollama pull qwen2.5:3b
   ```
2. Configure `/data/Projects/tutorengine/.env`:
   ```env
   APP_HOST=127.0.0.1
   APP_PORT=8001
   SERVE_DEMO_UI=false
   INTERNAL_API_KEY=<your-generated-secret>
   # Optional for cloud Gemini option in UI dropdown:
   GEMINI_API_KEY=
   ```
3. *(First time on a fresh machine)* download local speech weights (`faster_whisper` + `kokoro`):
   ```bash
   cd /data/Projects/tutorengine
   .venv/bin/python -m app.speech.setup_models --stt faster_whisper --tts kokoro
   ```
4. Start `tutor-engine` bound to localhost (`127.0.0.1:8001`):
   ```bash
   cd /data/Projects/tutorengine
   .venv/bin/python -m app.main
   ```

### Option B — Run `tutor-engine` in Docker Compose

`tutor-engine/docker-compose.yml` starts an isolated `ollama` container (`ollama_data` volume), `ollama-init` (auto-pulls `qwen2.5:3b`), and `tutor-engine` (1 worker). Note it binds container `8000` to `${TUTOR_BIND_IP:-127.0.0.1}:${TUTOR_PORT:-8000}`.

1. Configure `/data/Projects/tutorengine/.env`:
   ```env
   TUTOR_BIND_IP=127.0.0.1
   TUTOR_PORT=8001
   SERVE_DEMO_UI=false
   INTERNAL_API_KEY=<your-generated-secret>
   OLLAMA_MODEL=qwen2.5:3b
   OLLAMA_AUTO_PULL=true
   # Optional:
   GEMINI_API_KEY=
   ```
   *(Do **not** set `DOCKER_OLLAMA_BASE_URL` to `localhost`; Compose sets `http://ollama:11434` internally.)*
2. *(First time on a fresh machine with empty `./models/`)* download STT/TTS weights into `./models`:
   ```bash
   cd /data/Projects/tutorengine
   docker compose --profile setup run --rm speech-models-init
   ```
3. Build & start the container stack:
   ```bash
   cd /data/Projects/tutorengine
   docker compose up -d --build
   docker compose logs -f ollama-init tutor-engine
   ```
4. Verify locally before opening any tunnel:
   ```bash
   curl -s http://127.0.0.1:8001/api/health
   curl -s -H "X-Internal-API-Key: <your-generated-secret>" http://127.0.0.1:8001/api/ai/providers
   ```
   - **NVIDIA GPU acceleration**: Uncomment `deploy.resources.reservations.devices` in `/data/Projects/tutorengine/docker-compose.yml` (requires `nvidia-container-toolkit`).
   - **Editing configs/skills without rebuilding image**: Uncomment `./config:/app/config:ro`, `./skills:/app/skills:ro`, and `./policies:/app/policies:ro` in `docker-compose.yml`, then run `docker compose restart tutor-engine`.

---

## 6. Exposing Local `tutor-engine` via `ngrok` (or `zrok`) & Wiring to Cloud Backend

Vidhwan's `backend/services/tutor_engine_client.py` automatically adds `ngrok-skip-browser-warning: true` and `skip_zrok_interstitial: true` headers plus `8s` health-check timeouts whenever `TUTOR_ENGINE_URL` is non-loopback, so free tunnels pass straight through to JSON.

### Option 1 — `ngrok` (with Free Persistent Static Domain)
1. Install `ngrok` and add your auth token (`ngrok config add-authtoken <TOKEN>`).
2. In the [ngrok dashboard](https://dashboard.ngrok.com/domains), claim your **1 free static domain** (e.g. `my-vidhwan-tutor.ngrok-free.app`) so the URL never changes on restart.
3. Start the tunnel targeting local `tutor-engine` port `8001` (whether native `.venv` or Docker with `TUTOR_PORT=8001`):
   ```bash
   ngrok http --domain=my-vidhwan-tutor.ngrok-free.app 8001
   ```
   *(If you use an ephemeral domain instead: `ngrok http 8001`, then copy the HTTPS forwarding URL and update `TUTOR_ENGINE_URL` on your cloud backend.)*

### Option 2 — `zrok` (Persistent Reserved URL)
```bash
# One-time reserve
zrok reserve public http://127.0.0.1:8001 --unique-name vidhwan-tutor
# Run each time (gives a fixed https://<token>.share.zrok.io URL)
zrok share reserved <your-reserved-token>
```

### Wire Tunnel to Cloud Vidhwan Backend
Set these environment variables on your cloud Vidhwan backend (Railway / Render / Fly.io / Cloud Run):
```env
TUTOR_ENGINE_URL=https://my-vidhwan-tutor.ngrok-free.app
TUTOR_ENGINE_API_KEY=<exact-same-secret-as-INTERNAL_API_KEY>
TUTOR_ENGINE_AI_PROVIDER=auto
TUTOR_ENGINE_TIMEOUT_S=300
```
*(No trailing slash on `TUTOR_ENGINE_URL`.)*

### Tunnel Security & Session Recovery Notes
- **Authentication**: Never leave `INTERNAL_API_KEY` blank when exposing port `8001` via `ngrok`/`zrok`. Every `/api/*` request (except `/api/health`) is rejected with `401` unless `X-Internal-API-Key` matches.
- **Keep `SERVE_DEMO_UI=false`**: Prevents exposing `tutor-engine`'s standalone demo page publicly.
- **Seamless restarts**: If you restart your laptop or `tutor-engine`, in-memory `tutor-engine` sessions reset, but Vidhwan's `backend/services/tutor_chat_service.py` catches `404 Session not found` automatically and recreates the session from PostgreSQL problem/question context on the next message.

---

## 7. Running All 3 Servers Locally Together (Development Mode)

Use this when running **PostgreSQL (`:5433`) + Tutor Engine (`:8001`) + Vidhwan Backend (`:8000`) + Vidhwan Frontend (`:3000`)** on your own machine.

### Method A — One-Command Launcher
With Docker PostgreSQL running (`docker compose up -d db`):
```bash
cd /data/Projects/vidhwan/Vidwan-Lab-Project
./start.sh
# To stop:
./stop.sh
```
*(Remember to ensure `INTERNAL_API_KEY` in `/data/Projects/tutorengine/.env` matches `TUTOR_ENGINE_API_KEY` in `backend/.env`.)*

### Method B — 3 Separate Terminals (Recommended for Logs & Debugging)

**Ensure PostgreSQL is up (`127.0.0.1:5433`):**
```bash
cd /data/Projects/vidhwan/Vidwan-Lab-Project
docker compose up -d db
```

**Terminal 1 — Standalone `tutor-engine` (`127.0.0.1:8001`):**
```bash
cd /data/Projects/tutorengine
APP_HOST=127.0.0.1 APP_PORT=8001 SERVE_DEMO_UI=false INTERNAL_API_KEY="dev-secret" \
  .venv/bin/python -m app.main
```

**Terminal 2 — Vidhwan FastAPI Backend (`127.0.0.1:8000`):**
*(Confirm `backend/.env` has `TUTOR_ENGINE_URL=http://127.0.0.1:8001` and `TUTOR_ENGINE_API_KEY=dev-secret`.)*
```bash
cd /data/Projects/vidhwan/Vidwan-Lab-Project/backend
AUTO_SEED_ON_STARTUP=true .venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
```

**Terminal 3 — Vidhwan Next.js Frontend (`127.0.0.1:3000`):**
```bash
cd /data/Projects/vidhwan/Vidwan-Lab-Project/frontend
BACKEND_API_BASE="http://127.0.0.1:8000" NEXT_PUBLIC_API_BASE="" \
  npm run dev -- --hostname 127.0.0.1 --port 3000
```
Open **`http://localhost:3000`** (`/coding` for Coding Tutor, `/interview` for AI Interview Tutor).

---

## 8. Which File to Edit to Change AI Models or Any Config

### A. Tutor Engine (`/data/Projects/tutorengine/`)
Restart `tutor-engine` after editing any config, policy, or skill file.

| What You Want to Change | File to Edit | Key(s) / Details |
|---|---|---|
| **Default AI provider (`ollama` vs `gemini`)** | `/data/Projects/tutorengine/config/ai.yaml` | `default_provider: ollama` or `gemini` |
| **Ollama model name (e.g. `qwen2.5:7b`, `llama3.2`), context length, temp, max tokens, timeout** | `/data/Projects/tutorengine/config/ai.yaml` *(and optionally `config/config.yaml`)* | `providers.ollama.model`, `context_length`, `temperature`, `max_output_tokens`, `request_timeout`, `retry_attempts` |
| **Quick env override for Ollama/Gemini model without editing YAML** | `/data/Projects/tutorengine/.env` | `OLLAMA_MODEL=...`, `OLLAMA_BASE_URL=...`, `GEMINI_API_KEY=...`, `GEMINI_MODEL=...` |
| **Gemini model ID (e.g. `gemini-3.8-flash`, `gemini-3.5-flash-lite`)** | `/data/Projects/tutorengine/config/ai.yaml` | `providers.gemini.model`, `temperature`, `max_output_tokens`, `request_timeout` |
| **Enable/disable UI provider switcher dropdown** | `/data/Projects/tutorengine/config/ai.yaml` | `session.allow_provider_selection`, `session.pin_provider_on_session_start` |
| **Session history window, max sessions, max message chars** | `/data/Projects/tutorengine/config/config.yaml` | `sessions.history_limit`, `sessions.max_sessions`, `sessions.max_message_chars` |
| **Speech-to-Text (STT) model/provider** | `/data/Projects/tutorengine/config/speech.yaml` | `stt.provider` (`faster_whisper` \| `whisper_cpp`), `stt.providers.faster_whisper.model` (`small.en`), `device`, `compute_type`, `audio.*` limits |
| **Text-to-Speech (TTS) voice/provider** | `/data/Projects/tutorengine/config/speech.yaml` | `tts.provider` (`kokoro` \| `piper` \| `browser`), `providers.kokoro.voice` (`af_heart`), `speed`, `device` |
| **Enable/disable skills (`socratic_coding_tutor`, `interview_prep`, `english_speaking_tutor`)** | `/data/Projects/tutorengine/config/skills.yaml` | `modules[].enabled` |
| **Global security & prompt-injection guardrails** | `/data/Projects/tutorengine/policies/global/*.md` | `security.md`, `instruction_hierarchy.md`, `behavioral_constraints.md` |
| **Coding Tutor prompt, policy, code-line spoiler cap (`max_code_lines_unsolved`)** | `/data/Projects/tutorengine/skills/socratic_coding_tutor/` | `skill.md`, `policy.md`, `config.yaml` (`enforcement.max_code_lines_unsolved`, `items.reference_requires_solved`), `examples.yaml` |
| **Interview Prep rubric threshold (`70`), scoring weights (`50/30/20`), skill & examples** | `/data/Projects/tutorengine/skills/interview_prep/` | `skill.md`, `policy.md`, `config.yaml` (`evaluation.threshold`, `evaluation.scoring.*`, `evaluation.behavior.allow_retry`), `examples.yaml` |
| **Speaking Tutor persona, scenarios & examples** | `/data/Projects/tutorengine/skills/english_speaking_tutor/` | `skill.md`, `policy.md`, `config.yaml`, `examples.yaml` |

### B. Vidhwan Backend (`/data/Projects/vidhwan/Vidwan-Lab-Project/backend/`)
Restart Vidhwan backend after changing config files or `.env`.

| What You Want to Change | File to Edit | Key(s) / Details |
|---|---|---|
| **Tutor Engine connection, default AI provider (`auto`/`ollama`/`gemini`), timeout** | `backend/.env` *(overrides)* or `backend/config.yaml` | `TUTOR_ENGINE_URL`, `TUTOR_ENGINE_API_KEY`, `TUTOR_ENGINE_AI_PROVIDER`, `TUTOR_ENGINE_TIMEOUT_S` (`tutor_engine.*` in `config.yaml`) |
| **Direct fallback LLM presets (when Tutor Engine is unreachable)** | `backend/config.yaml` | `active_profile` (`ollama_local` / `openrouter_free` / `gemini_free` via `profiles.*`) and `llms.<preset>.model_name`, `max_tokens`, `timeout_s` |
| **Code compiler versions & sandbox timeout** | `backend/config.yaml` | `sandbox.base_url`, `sandbox.request_timeout_s`, `sandbox.compilers.{python,java,cpp,c}` |
| **Vidhwan Speech & Sarvam AI config** | `backend/config.yaml` + `backend/.env` | `speech.*`, `sarvam.*`, `SARVAM_API_KEY` |
| **Daily per-user chatbot rate limit (60 turns/day)** | `backend/services/tutor_chat_service.py` | `daily_limit` argument in `check_and_increment_limit(...)` |
| **Allowed browser CORS origins** | Backend env vars (or `.env`) | `CORS_ORIGINS`, `CORS_ORIGIN_REGEX` |

### C. Vidhwan Frontend (`/data/Projects/vidhwan/Vidwan-Lab-Project/frontend/`)

| What You Want to Change | File to Edit | Key(s) / Details |
|---|---|---|
| **Remote Backend URLs & Mock Fallback toggle** | Cloud env vars / `frontend/.env.local` | `BACKEND_API_BASE`, `NEXT_PUBLIC_API_BASE`, `NEXT_PUBLIC_USE_MOCK_FALLBACK` |
| **Local dev Next.js proxy timeout (300s)** | `frontend/next.config.mjs` | `experimental.proxyTimeout` |
| **Starter prompt chips or chatbot UI behavior** | `frontend/components/tutor/TutorChatbot.js` | `CODING_STARTER_PROMPTS`, UI controls |
| **OTP SMTP mail delivery** | Cloud env vars / `frontend/.env.local` + `frontend/lib/mailBot.js` | `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `SMTP_FROM` |

---

## 9. Verification & Troubleshooting Checklist

### Verify Every Hop After Deployment

1. **Local Tutor Engine** (on your PC):
   ```bash
   curl --noproxy '*' -s http://127.0.0.1:8001/api/health
   # Expect: {"status":"ok","ai_available":true,"message":"Ready."}
   ```
2. **Through `ngrok` / `zrok` Tunnel** (from anywhere):
   ```bash
   curl -s -H "ngrok-skip-browser-warning: true" -H "skip_zrok_interstitial: true" \
     -H "X-Internal-API-Key: <your-secret>" \
     "https://<your-tunnel-domain>/api/ai/providers"
   ```
3. **Cloud Vidhwan Backend → Tunnel + Neon DB**:
   ```bash
   curl -s "https://<your-backend-domain>/api/tutor/health"
   # Expect: "reachable": true, "auth_ok": true, "ai_available": true
   curl -s "https://<your-backend-domain>/api/health"
   # Expect non-zero question/problem counts (300, 400, 60, 40, ...)
   ```
4. **Cloud Frontend Browser Test**:
   - Open `https://<your-frontend-domain>/coding` and `/interview`.
   - Confirm browser DevTools Network tab calls `https://<your-backend-domain>/api/tutor/...` with `201` / `200` and zero CORS errors.

### Common Issues & Fixes

| Symptom | Cause & Fix |
|---|---|
| `/api/tutor/health` shows `"auth_ok": false` (`401`) | `TUTOR_ENGINE_API_KEY` on Vidhwan backend doesn't match `INTERNAL_API_KEY` on local `tutor-engine`. Update and restart both. |
| `"Tutor Engine returned invalid JSON"` through ngrok/zrok | Make sure `Vidwan-Lab-Project` includes the `perfect` branch updates sending `ngrok-skip-browser-warning` & `skip_zrok_interstitial` and verify `TUTOR_ENGINE_URL` has no trailing slash or typos. |
| Browser shows CORS error calling backend | Add your exact frontend origin (`https://your-app.vercel.app`, no trailing slash) to `CORS_ORIGINS` (or pattern to `CORS_ORIGIN_REGEX`) on the backend and restart it. |
| Slow `qwen2.5:3b` timing out (`504`) | Ensure `TUTOR_ENGINE_TIMEOUT_S=300` on backend, set `NEXT_PUBLIC_API_BASE` on Vercel/Netlify so browser skips Vercel's proxy limit, or put `GEMINI_API_KEY` in `tutorengine/.env` and pick Gemini in the chatbot UI dropdown. |
| `Session not found (404)` after restarting PC | Handled automatically by `tutor_chat_service.py` on the next chat message (recreates session with DB item context). |
