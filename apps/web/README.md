# Dashboard (Stage 3)

Next.js 15 + TypeScript + Tailwind v4 dark dashboard for CommentPilot, with
signup/login and a per-user session.

## Run

```bash
# terminal 1 - backend
cd apps/api && ../../.venv/bin/uvicorn app.main:app --reload --port 8000

# terminal 2 - dashboard
cd apps/web && npm install && npm run dev   # http://localhost:3000
```

The dashboard talks to the API server-side (`API_URL`, default
`http://127.0.0.1:8000`). Browser toggles go to a same-origin route handler
(`/api/automations/[type]`) which proxies to FastAPI, so no CORS is needed.

## What is real

- Overview counters are live `COUNT` queries from the API.
- All six automation cards read and write the `automations` table.
- ON/OFF and Approval/Auto persist across reloads.
- Connection banner and permission chips come from `/api/v1/status` and say
  `pending` because Meta access does not exist yet.

## Auth

`/login` and `/signup` post to same-origin route handlers that proxy FastAPI and
pass the API's HttpOnly session cookie back to the browser. The dashboard server
component forwards that cookie to every per-user API call and redirects to
`/login` when there is no valid session. Logout revokes the session server-side.

## What is not real yet

- No Instagram account is connected; no comment or DM has ever been processed.
- Sidebar items other than Overview are placeholders for later stages.
- No password reset / email verification yet, and no admin UI (admin endpoints
  exist and are tested, but there is no admin screen).
