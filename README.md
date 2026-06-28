# Blog to Podcast Agent
![App screenshot](demo.png)
Turn any blog post into a narrated podcast episode. Paste a URL, watch it
get scraped, summarized by a local LLM, and converted to speech — live,
end to end, in the browser.

This started as a single-file Streamlit script and was rebuilt as a
proper two-tier system (separate frontend and backend, real persistence,
live progress updates) as a system design learning project. This README
documents both the **what** and the **why** behind every architectural
decision.

**Repos:**
- Backend (this repo): FastAPI, SQLite, the actual pipeline
- Frontend: [podcast-agent-frontend](../../podcast-agent-frontend) — Next.js, TypeScript, Tailwind

---

## Table of contents

- [What it does](#what-it-does)
- [Architecture overview](#architecture-overview)
- [Why these specific decisions](#why-these-specific-decisions)
- [Request flow, step by step](#request-flow-step-by-step)
- [Data model](#data-model)
- [API reference](#api-reference)
- [Project structure](#project-structure)
- [Setup](#setup)
- [Known limitations](#known-limitations)
- [What I'd do differently in production](#what-id-do-differently-in-production)

---

## What it does

1. You paste a blog URL and pick a narrator voice.
2. The backend scrapes the blog (Firecrawl), summarizes it into a
   podcast-style script using a **local** LLM (Ollama, so no summarization
   cost or data leaving your machine), then generates audio narration
   (ElevenLabs).
3. The frontend shows live progress as each step completes, then plays
   the finished audio.
4. Past episodes are kept in a history list you can revisit.

## Architecture overview

```
┌─────────────────────┐         ┌────────────────────────┐
│  Next.js Frontend     │  HTTP  │   FastAPI Backend        │
│  (React, TypeScript)  │◄──────►│   (Python)                │
│                        │  WS    │                           │
│  - URL + voice form    │        │  - REST: /jobs, /voices   │
│  - Live job status     │        │  - WebSocket: /ws/jobs/:id│
│  - History panel       │        │  - Background pipeline    │
│  - Audio player        │        │  - SQLite persistence     │
└────────────────────────┘        └───────────┬───────────────┘
                                               │
                  ┌────────────────────────────┼────────────────────────────┐
                  │                            │                            │
           ┌──────▼──────┐            ┌────────▼────────┐          ┌────────▼────────┐
           │  Firecrawl    │            │  Ollama (local)   │          │  ElevenLabs       │
           │  (scraping)   │            │  llama3.2          │          │  (text-to-speech)  │
           └───────────────┘            └────────────────────┘          └────────────────────┘
```

The backend and frontend are **separate repos, separate processes,
separate deploys** — they only ever talk over a defined HTTP/WebSocket
contract. Nothing imports across that boundary. This was a deliberate
constraint, not an accident: it's what forces an explicit API contract
(see [API reference](#api-reference)) instead of an implicit one.

## Why these specific decisions

This section is the part most READMEs skip, but it's the actual point of
this project — the reasoning behind each choice, including the tradeoffs
accepted.

### Why a job queue instead of one big synchronous request

Scrape → summarize → generate audio is a multi-step, multi-second (often
multi-*minute*, depending on the blog and local hardware) pipeline. A
single blocking HTTP request that doesn't return until all three steps
finish is bad design for this: browsers and proxies time out long
requests, there's no way to show granular progress, and it ties up a
server thread for the entire duration.

Instead: `POST /jobs` returns a `job_id` immediately (sub-second), and the
actual work happens in the background. The client then watches progress
via WebSocket (live) with a REST polling fallback (resilient). This is the
same pattern behind video transcoding, large report generation, or any
"submit now, result later" system.

### Why SQLite as the source of truth, with a WebSocket on top — not the
### other way around

The WebSocket is a **notification channel**, not where job state lives.
Every status change is written to the database first, then broadcast.
This means:

- If a client's socket connection drops mid-job, `GET /jobs/{id}` always
  has the real, current answer — nothing is lost, the live channel is
  just temporarily degraded to polling.
- If the backend restarts, no in-memory state is lost for jobs that
  already reached a terminal state (though see
  [Known limitations](#known-limitations) re: jobs *in flight* during a
  restart).
- Debugging is straightforward: the database is always inspectable and
  authoritative, independent of whether any browser is currently
  connected.

A real race condition surfaced during development that proves why this
matters: if a job's pipeline fails almost instantly (e.g. a missing
dependency), it's possible for the WebSocket broadcast to fire *before*
the frontend finishes connecting — the message gets sent to an empty
room and is lost forever, because WebSocket broadcasts are fire-and-forget.
The fix: when a client connects to `/ws/jobs/{id}`, the backend immediately
sends the job's *current* state from the database, before listening for
any future pushes. This closes the most common version of the race
(though not a fully gap-proof one — see limitations).

### Why direct SDK calls instead of an agent framework (agno)

The original project used the `agno` agent framework with declared tools
(`FirecrawlTools`, `ElevenLabsTools`). This rebuild calls the Firecrawl,
Ollama, and ElevenLabs SDKs directly instead, for a specific reason:

Agent frameworks earn their value when **the model decides what to do
next** — which tool to call, in what order, whether to retry with a
different approach. This pipeline doesn't do any of that: it's always
exactly `scrape → summarize → generate_audio`, in that order, no branching.
The LLM is only ever used for one task (summarization). Wrapping a fixed,
linear pipeline in an agent abstraction adds an extra layer of
indirection (and an extra dependency whose response-shape can change
between versions) without buying any actual agentic behavior.

If a genuinely agentic feature gets added later — e.g. "if the scraped
content is too short or looks like an error page, decide whether to retry
with different scrape options or ask the user for a different URL" — that
would be a real decision point worth wrapping in an agent loop. Until
then, explicit Python control flow is more debuggable and has fewer moving
parts.

### Why two separate repos instead of a monorepo

Splitting frontend and backend into separate repos (rather than one repo
with `/frontend` and `/backend` folders) forces the API to be treated as a
real contract between two independently deployable systems, rather than
something that can be casually broken by editing both sides "together" in
one commit. It's a closer approximation of how frontend and backend teams
actually work at companies with separate deploy pipelines.

### Why BackgroundTasks instead of a real task queue (Celery/RQ/Arq)

FastAPI's `BackgroundTasks` is the simplest possible way to run work after
a response is returned — it runs in the same process, right after the
response is sent. This was a deliberate choice to keep the system's moving
parts minimal while learning the rest of the stack (WebSockets, job
modeling, frontend/backend separation). The real cost of this choice is
listed explicitly in [Known limitations](#known-limitations) below — it's
not a free simplification, and the README says so rather than hiding it.

### Why WebSockets instead of just polling

Polling (the frontend periodically asking "are you done yet?") is simpler
to implement, but WebSockets let the server push updates the instant they
happen, with no wasted requests and no polling-interval lag. The tradeoff
is real complexity: connection lifecycle handling, the race condition
described above, and the need for a polling fallback anyway in case the
socket drops. This project intentionally took on that complexity as a
learning goal — the fallback-to-polling logic in `useJobSocket` exists
specifically so a flaky WebSocket degrades the experience rather than
breaking it.

## Request flow, step by step

```
1. User submits a blog URL + voice selection
   POST /jobs  { "url": "...", "voice_id": "..." }
   → { "job_id": "abc123" }
   (a Job row is inserted into SQLite, status = "pending")

2. Frontend immediately:
   a) calls GET /jobs/abc123 once (snapshot, in case the job already
      changed state before the socket connects)
   b) opens a WebSocket to /ws/jobs/abc123

3. Backend's background task (FastAPI BackgroundTasks) runs the pipeline:
      status -> "scraping"          (DB write + WS broadcast)
      [Firecrawl scrapes the blog]
      status -> "summarizing"       (DB write + WS broadcast)
      [Ollama, running locally, summarizes the scraped content]
      status -> "generating_audio"  (DB write + WS broadcast, includes summary_text)
      [ElevenLabs converts the summary to speech, saved to disk]
      status -> "done"              (DB write + WS broadcast, includes audio_url)

      (if any step throws, status -> "failed" with error_message, and the
      job is never left silently stuck in an earlier state)

4. Frontend updates its UI on every WebSocket message; on "done", shows
   the audio player. If the socket disconnects before "done", the
   frontend falls back to polling GET /jobs/abc123 every few seconds
   until it reaches a terminal state.

5. Once a job reaches "done" or "failed", the history panel refetches
   GET /jobs so the completed episode appears in the list.
```

## Data model

A single `jobs` table (SQLite):

| Column | Type | Notes |
|---|---|---|
| `id` | string (UUID) | Primary key |
| `url` | string | The blog URL submitted |
| `voice_id` | string | Selected ElevenLabs voice |
| `status` | enum | `pending` / `scraping` / `summarizing` / `generating_audio` / `done` / `failed` |
| `summary_text` | text, nullable | Set once summarization completes |
| `audio_filename` | string, nullable | Set once audio generation completes |
| `error_message` | text, nullable | Set only if the job fails |
| `created_at` / `updated_at` | datetime | |

`status` is a real enum, not a free-text string — this means the database
(and Python) reject an invalid status like a typo at write time, rather
than letting bad data sit silently in the table.

## API reference

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Liveness check |
| `GET` | `/voices` | List available preset narrator voices |
| `POST` | `/jobs` | Create a job. Body: `{ "url": string, "voice_id": string }` → `{ "job_id": string, "status": string }` |
| `GET` | `/jobs` | List past jobs, most recent first. Query params: `limit`, `offset` |
| `GET` | `/jobs/{job_id}` | Full current state of one job |
| `WS` | `/ws/jobs/{job_id}` | Live status updates; sends current state immediately on connect, then pushes on every change |
| `GET` | `/audio/{filename}` | Static file serving for generated audio |

Full interactive docs (Swagger UI) are available at `/docs` once the
server is running.

## Project structure

```
podcast-agent-backend/
├── app/
│   ├── main.py          FastAPI app setup, CORS, static file serving, routes
│   ├── config.py        Centralized settings (reads from .env)
│   ├── database.py      SQLAlchemy engine/session setup
│   ├── models.py        Job table definition (SQLAlchemy)
│   ├── schemas.py       Request/response shapes (Pydantic) - the API contract
│   ├── voices.py        Preset narrator voice list + validation
│   ├── websockets.py    Connection manager + shared message-building helper
│   ├── pipeline.py       Scrape -> summarize -> generate audio orchestration
│   └── routers/
│       └── jobs.py       /jobs, /voices, /ws/jobs/{id} endpoints
├── audio_generations/    Generated .mp3 files (served statically)
├── requirements.txt
└── .env.example
```

```
podcast-agent-frontend/
├── app/
│   ├── layout.tsx        Root layout, fonts, page metadata
│   ├── page.tsx          Main page: form, status, history, audio player
│   └── globals.css        Theme tokens (color/font CSS variables) + animations
├── lib/
│   ├── api.ts             REST calls to the backend
│   └── types.ts           TypeScript types mirroring the backend's API schemas
├── hooks/
│   └── useJobSocket.ts    WebSocket + polling-fallback logic for live job status
└── components/
    ├── UrlForm.tsx         URL input + voice dropdown
    ├── JobStatus.tsx       Step-by-step "production log" progress display
    ├── AudioPlayer.tsx      Audio playback + download link
    └── HistoryPanel.tsx     Past episodes list
```

### Design language

The frontend's visual identity is built around the literal subject of the
app — text becoming sound — rather than generic "AI product" styling. A
warm paper background and serif headline evoke print/manuscript; the
pipeline's progress is shown as a numbered "production log" instead of a
generic progress bar; the currently active step renders as an animated
waveform, which is the one deliberate signature element tying the visual
language directly to the product's actual function.

## Setup

### Prerequisites
- Python 3.10+
- Node.js 18+
- [Ollama](https://ollama.com/download) installed and running locally
- A [Firecrawl](https://firecrawl.dev) API key
- An [ElevenLabs](https://elevenlabs.io) API key (only the **Text to
  Speech** permission is needed on the key)

### Backend

```bash
cd podcast-agent-backend
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt

ollama pull llama3.2:latest

cp .env.example .env
# edit .env: set FIRECRAWL_API_KEY and ELEVEN_LABS_API_KEY

uvicorn app.main:app --reload --port 8000
```

Visit `http://localhost:8000/docs` to confirm it's running.

### Frontend

```bash
cd podcast-agent-frontend
npm install
cp .env.local.example .env.local   # defaults already point at localhost:8000
npm run dev
```

Visit `http://localhost:3000`.

## Known limitations

These are documented deliberately, not discovered later — each one is a
real, accepted tradeoff for keeping this project's scope appropriate to
its purpose (learning system design fundamentals), not an oversight.

- **`BackgroundTasks`, not a real task queue.** If the backend process
  restarts while a job is mid-pipeline, that job is permanently stuck at
  whatever status it last reached — there's no retry, no recovery, no
  persistence of the background task itself (only of the job's last known
  state). A production system would use Celery, RQ, or Arq with Redis,
  which persist queued/in-flight work independently of any one running
  process.
- **No authentication.** Anyone who can reach this API can create jobs
  and see job history. Fine for local/personal use; would need API keys
  or real user auth before any public deployment.
- **SQLite, not Postgres.** Appropriate for a single-instance local app;
  would not handle concurrent writes well under real multi-user load.
- **No database migrations.** Schema changes (like adding the `voice_id`
  column) require manually deleting and recreating the local SQLite file
  during development. A production app would use Alembic for proper
  migrations instead.
- **The WebSocket "send current state on connect" fix narrows the
  connect/broadcast race but doesn't fully close it.** A status change
  that happens in the exact window between "snapshot sent" and "started
  listening for broadcasts" could theoretically still be missed. A fully
  gap-proof version would need sequence numbers so the client can detect
  it missed an update and re-fetch — more rigor than this project's scope
  needs, but worth knowing as the "next level" if it ever matters.
- **Ollama must be reachable from wherever the backend runs.** Locally,
  this just means Ollama running on the same machine. If this backend is
  ever deployed to the cloud, Ollama needs to be reachable over the
  network from there too (or summarization would need to move to a cloud
  LLM API instead).
- **History uses offset-based pagination.** Fine at this scale; a
  high-traffic version would use cursor-based pagination to avoid the
  performance cliff offset pagination hits on very large tables.
- **Preset voice IDs were not verified against a live ElevenLabs API call
  during development** (only the original project's existing voice was
  confirmed working). If a voice 404s, check the ElevenLabs dashboard's
  Voice Library for current valid IDs.

## What I'd do differently in production

A few of the "known limitations" above point directly at what a
production-hardening pass would tackle, roughly in priority order:

1. Swap `BackgroundTasks` for Celery/RQ + Redis, so in-flight jobs survive
   a backend restart and failed jobs can be retried automatically.
2. Add authentication (even simple API-key auth) before any public
   deployment.
3. Move to Postgres and add Alembic migrations.
4. Add sequence numbers to WebSocket messages to make the "did I miss an
   update" problem fully solvable client-side.
5. Decide where Ollama lives relative to the deployed backend — same host,
   or swap to a cloud LLM API for summarization if the backend needs to
   scale independently of any one machine running Ollama.
