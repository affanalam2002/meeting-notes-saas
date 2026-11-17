# Meeting Notes SaaS

[![CI](https://github.com/affanalam2002/meeting-notes-saas/actions/workflows/ci.yml/badge.svg)](https://github.com/affanalam2002/meeting-notes-saas/actions/workflows/ci.yml)

Upload a meeting recording, get back structured notes: one-paragraph summary, topics discussed, action items (with assignees), and decisions made. Transcription runs locally via Whisper; summarization runs through Claude with structured tool-use output so you always get valid JSON back — never prose that has to be parsed.

Built to demonstrate a complete production-style full-stack app: background processing, relational state with a proper ORM, typed API contracts, and a clean React front end.

## Stack

**Backend** — FastAPI · SQLAlchemy · SQLite · faster-whisper · Anthropic SDK

**Frontend** — Next.js 14 (App Router) · TypeScript · Tailwind

## Why these choices

- **Whisper locally, not the OpenAI API** — faster-whisper with the `base.en` model is ~140 MB, runs on CPU, and means no second API key for reviewers.
- **Claude tool-use for structure** — instead of prompting for "JSON with these fields" and hoping, we register a `save_notes` tool with a typed schema; Claude calls it, we read the arguments. Zero JSON parsing failures.
- **SQLite** — zero-config persistence, lives in one file. Swap the DB URL for Postgres to scale.
- **FastAPI BackgroundTasks** — simpler than Celery for a portfolio demo; structure is identical so the swap is mechanical.

## Architecture

```
                    ┌──────────────┐
 upload (mp3/m4a)   │  /meetings   │ creates row (status=pending)
 ───────────────►   │              │ schedules background job
                    └──────┬───────┘
                           │
                ┌──────────▼──────────┐
                │  background worker  │
                │  ┌──────────────┐   │  status=transcribing
                │  │   Whisper    │   │
                │  └──────┬───────┘   │
                │         │           │  status=summarizing
                │  ┌──────▼───────┐   │
                │  │  Claude +    │   │
                │  │  tool-use    │   │  status=ready
                │  └──────────────┘   │
                └─────────────────────┘
                           │
                    ┌──────▼───────┐
 poll /meetings/:id │   SQLite     │
 ◄──────────────────│              │
                    └──────────────┘
```

## Quick start

You need: Python 3.11, Node 20, and an Anthropic API key. `ffmpeg` is required by faster-whisper — install with `brew install ffmpeg` on macOS.

```bash
# 1. Backend
cd backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # set ANTHROPIC_API_KEY
uvicorn main:app --reload --port 8000
```

```bash
# 2. Frontend (in a second terminal)
cd frontend
npm install
npm run dev
```

Open http://localhost:3000, upload a recording, watch it process.

## Tests

```bash
cd backend
pytest
```

Tests exercise the full API with mocked Whisper and Claude — create/list/get/delete, schema validation, the background pipeline writing status transitions correctly, and the error path when transcription fails.

## What's intentionally out of scope

- **Auth / multi-tenancy** — single-user tool; adding Auth.js + per-user scoping is straightforward.
- **Streaming transcription** — Whisper batch is simpler and fine for <30-minute recordings.
- **Speaker diarization** — pyannote integrates cleanly; left out to keep dependencies manageable.

## License

MIT
