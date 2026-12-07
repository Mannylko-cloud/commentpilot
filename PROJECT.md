# CommentPilot — project file (resume from here)

Ye file project ka poora status ek jagah rakhti hai. Kal jab continue karna ho,
ye padh lo — phir isi chat me "Stage 4 continue karo" likh do.

- Product: **CommentPilot** — Smart Replies. Zero Effort.
- Platform: Instagram automation for **@deejaymannyofficial**, Meta ki official API par.
- Stack: Next.js 15 dashboard + FastAPI backend + SQLite/Postgres + Alembic.
- Last saved: rebrand to CommentPilot + logo (commit `cfb6168`), Meta setup doc for
  the new Instagram Login flow (commit `dc89169`).

## Kaise chalaun (local, 2 terminal)

```bash
# 0) ek baar
python3 -m venv .venv
.venv/bin/pip install -r apps/api/requirements.txt
cd apps/web && npm ci && cd ../..

# 1) backend
cd apps/api
../../.venv/bin/python -m alembic upgrade head
../../.venv/bin/uvicorn app.main:app --reload --port 8000

# 2) dashboard (doosre terminal me)
cd apps/web && npm run dev
```

Kholo: <http://localhost:3000> — backend chal raha hona chahiye, warna dashboard
"API se connection nahi ho paya" dikhayega.

Dev demo account (sirf local database ke liye): `manny@djmanny.local` /
`manny-stage3-demo`. Naya account signup page se bhi bana sakte ho.

## Stage status

| Stage | Kaam | Status |
| --- | --- | --- |
| 1 | Backend skeleton, 9-table schema, Alembic, Docker, `/health`, `/api/v1/status` | ✅ Done |
| 2 | Dark dashboard: Overview + 6 automation cards, toggles, Auto/Approval mode | ✅ Done |
| 3 | Signup/login/logout, scrypt hashing, server-side sessions, per-user isolation, admin role | ✅ Done — 55 tests pass |
| 4 | Instagram OAuth (Meta App + Business Login) | 🚧 Guide ready, aapka Meta App chahiye |
| 5 | AI reply engine (comment → AI reply, approval queue) | Queue |
| 6 | DM automation + booking flow | Queue |
| 7 | Analytics + activity history | Queue |
| 8 | Hardening, rate limits, deploy | Queue |

## Stage 4 ke liye kya chahiye

1. Meta Developer App — steps: `docs/META_SETUP.md` (naya Instagram Login flow).
2. Instagram **Business/Creator** account, public.
3. Mujhe dena hai: **Instagram App ID** + **Instagram App Secret**.
   Secret sirf `.env` me jata hai (`META_APP_SECRET`), git me nahi.

Uske baad OAuth code likha jayega: connect button, callback, short-lived →
60-day long-lived token, refresh job, aur connection status dashboard me.

## Zaroori sach

- Instagram abhi **connected nahi** hai, saare counters 0 hain. Stage 4 ke bina
  fake data nahi dikhaya jayega.
- Koi Meta permission **approved nahi** hai. App Review ke bina app sirf owner
  aur added testers ke accounts par kaam karta hai.
- Bulk/cold DMs kabhi nahi. Sirf 3 scopes: `instagram_business_basic`,
  `instagram_business_manage_comments`, `instagram_business_manage_messages`.
- Admin role ka code + tests hain, admin UI nahi. Password reset / email
  verification abhi nahi hai.
- Abhi tak koi public deploy nahi hua, lekin deploy ki taiyari ho gayi hai:
  `Dockerfile` (ek container me API + dashboard), `render.yaml`, `deploy/start.sh`
  aur steps `docs/DEPLOY.md` me. Host: Render (free) + Neon Postgres (free).
  Docker image yahan build nahi hui (sandbox me docker nahi hai) — container ka
  runtime shape standalone server se test kiya gaya hai.

## Commands jo kaam aayenge

```bash
# tests
cd apps/api && ../../.venv/bin/python -m pytest -q      # 55 passed

# typecheck + production build
cd apps/web && npm run typecheck && npm run build

# migration status
cd apps/api && ../../.venv/bin/python -m alembic current
```

## Docs

- `docs/META_SETUP.md` — Meta Developer App, step by step
- `docs/APP_REVIEW.md` — App Review checklist (jab doosre accounts jodne ho)
- `docs/OPERATIONS.md` — run/ops notes
- `README.md` — project overview
