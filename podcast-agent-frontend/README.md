# Blog to Podcast Agent — Frontend

Next.js (App Router + TypeScript + Tailwind) frontend for the Blog to
Podcast Agent. Talks to the companion FastAPI backend over REST + WebSocket.

## Setup

1. Make sure the backend is running (see the backend repo's README) —
   by default at `http://localhost:8000`.

2. Install dependencies:
   ```
   npm install
   ```

3. Configure the backend URL:
   ```
   cp .env.local.example .env.local
   ```
   Defaults to `http://localhost:8000`, which matches the backend's default.

4. Run the dev server:
   ```
   npm run dev
   ```
   Visit `http://localhost:3000`.

## How it works

1. User submits a blog URL → `POST /jobs` on the backend, which returns a `job_id`.
2. The `useJobSocket` hook immediately fetches the job's current state via
   REST, then opens a WebSocket to `/ws/jobs/{job_id}` for live updates.
3. As the backend pipeline progresses (scraping → summarizing →
   generating_audio → done), each status push updates the UI.
4. If the WebSocket connection drops before the job finishes, the hook
   falls back to polling `GET /jobs/{job_id}` every few seconds, so the
   result is never lost even if the live connection is flaky.
5. On `done`, the summary text and an audio player are shown.

## Project structure

```
app/
├── layout.tsx          Root layout, fonts, page metadata
├── page.tsx             Main page: form, status, audio player
lib/
├── api.ts               REST calls to the backend (createJob, getJob)
└── types.ts              TypeScript types mirroring the backend's API schemas
hooks/
└── useJobSocket.ts       WebSocket + polling-fallback logic for live job status
components/
├── UrlForm.tsx           Blog URL input + submit button
├── JobStatus.tsx          Step-by-step progress display
└── AudioPlayer.tsx        Audio playback + download link for the result
```

## Known limitations (intentional, for this learning phase)

- No job history — refreshing the page loses track of the current `job_id`
  (it's only held in React state). A later improvement: persist it in the
  URL (e.g. `/jobs/[id]`) or localStorage so a refresh doesn't lose your place.
- No styling system beyond Tailwind utility classes — fine for a learning
  project, but a polished version would want a component library or design system.
- No tests yet.
