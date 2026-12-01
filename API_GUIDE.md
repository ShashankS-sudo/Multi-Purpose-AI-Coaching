# Vidhwan Multi-Purpose AI Coaching Backend API Guide

- **API Base URL:** `http://127.0.0.1:8000`
- **Interactive Swagger UI:** `http://127.0.0.1:8000/docs`
- **OpenAPI JSON:** `http://127.0.0.1:8000/openapi.json`
- **PostgreSQL:** `127.0.0.1:5433/vidhwan` (auto-initialized and seeded on startup)
- **CORS:** Allows any `http://localhost:<port>` and `http://127.0.0.1:<port>` origin, plus comma-separated origins in `CORS_ORIGINS`.

## Running Locally

```bash
./start.sh   # Starts PostgreSQL (5433) + FastAPI Backend (8000)
./stop.sh    # Stops both cleanly
```

## Authentication & Multi-Tenant Headers

Protected learner endpoints accept two headers returned by `/api/auth/register` / `/api/auth/login` + `/api/auth/verify-otp`:

- `X-User-Id`: User UUID
- `X-User-Sha-Key`: User SHA access key
- Optional `X-Tenant-ID`: Tenant UUID (defaults cleanly on backend)

## Endpoint Summary

### Health & Locales
- `GET /api/health`
- `GET /api/locales/states` — 36 Indian States/UTs & 11 Sarvam AI supported languages
- `GET /api/locales/recommend?state=Karnataka` — Auto-recommended regional language for a state

### Auth & Preferences
- `POST /api/auth/register` — `{ name, email, password, age_band?, state?, language?, learning_mode? }` -> returns `user_id`, `user_sha_key`, `otp_code`
- `POST /api/auth/login` — `{ email, password }` -> returns `user_id`, `user_sha_key`, `otp_code`
- `POST /api/auth/verify-otp` — `{ email, otp, user_sha_key? }`
- `POST /api/auth/resend-otp` — `{ email }`
- `POST /api/auth/verify-session` — Validates headers
- `POST /api/auth/preferences` — Updates `{ state, language, learning_mode }`
- `GET /api/auth/me` — Current authenticated learner profile

### Placement Pack (Aptitude, 400 CS MCQs, Coding, Interviews, Resume, Mastery)
- `GET /api/aptitude/questions?node_id=&limit=25` (300 aptitude Qs)
- `POST /api/aptitude/check` — `{ question_id, chosen_option }`
- `GET /api/cs/questions?node_id=&difficulty=&limit=50` (400 CS MCQs across `cs_dsa`, `cs_daa`, `cs_oop`, `cs_cn`, `cs_os`, `cs_dbms`, `cs_se_sd`, `cs_coa` — 50 each)
- `POST /api/cs/check` — `{ question_id, chosen_option }`
- `POST /api/practice/explain` — `{ source, question_id }` (`source`: `"aptitude" | "cs_fundamentals" | "school"`)
- `POST /api/practice/start`, `POST /api/practice/answer`, `POST /api/practice/finish`
- `GET /api/coding/problems` (60 coding problems with starter code & sample tests)
- `POST /api/coding/run` — `{ problem_id, language, code, run_type }` (`language`: `"python" | "java" | "cpp" | "c"`; executes via OnlineCompiler.io or local subprocess fallback)
- `POST /api/coding/hint`, `POST /api/coding/unlock-solution`, `POST /api/coding/review`
- `GET /api/interview/questions` (40 interview questions across 8 subjects)
- `POST /api/interview/session/start` — `{ subject }`
- `POST /api/interview/session/{session_id}/answer` — `{ answer }`
- `GET /api/dashboard/readiness`
- `GET /api/plan/today?daily_minutes=60`
- `POST /api/plan/item/{item_id}/status`
- `POST /api/resume/review` (multipart form `file`, optional `job_description`)
- `GET /api/resume/{document_id}/download`, `DELETE /api/resume/{document_id}`

### School Revision Pack (CBSE Class 9–10 Maths, Minor-Safe)
- `GET /api/school/overview?node_id=` (12 lessons + 60 verified Maths questions)
- `POST /api/school/consent` — `{ guardian_name }`
- `POST /api/school/check` — `{ question_id, chosen_option }`
- `POST /api/school/tutor` — `{ message, topic? }` (scope-locked Class 9–10 Maths tutor with off-topic refusal)
- `GET /api/school/plan?minutes_per_day=30`
- `GET /api/school/teacher-dashboard` (aggregated struggling topics, no public leaderboards)

### Adult English & Sarvam AI Regional Bridge
- `GET /api/english/overview` (20 lessons, 150 vocab, 10 listening, 10 role-plays, 60 questions)
- `POST /api/english/proficiency/grade`
- `POST /api/english/translate` — `{ text, target_language, source_language }`
- `POST /api/english/tts` — `{ text, language_code, voice_id, provider }` (serves static `/audio/*`)
- `POST /api/english/stt` (multipart form `file`, `language_code`, `translate_to_english`)
- `POST /api/english/bridge-phrase` — `{ phrase, learning_mode, language }`
- `POST /api/english/speaking/evaluate`
- `POST /api/english/roleplay/start`, `POST /api/english/roleplay/{session_id}/turn`
