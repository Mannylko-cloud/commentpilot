# CommentPilot

AI-powered Instagram automation platform for **@deejaymannyofficial**.
Comments, eligible private replies, DM conversations and booking enquiries,
built on Meta's official Instagram API.

> **Stage 3 status:** backend skeleton + schema (Stage 1), dark dashboard with
> Overview and six automation cards (Stage 2), and multi-user email/password
> auth with server-side sessions, per-user data isolation and an admin role
> (Stage 3). Instagram OAuth, the AI engine and DM automation are later stages.
> No Meta credential has been granted and nothing is connected to Instagram yet.

## Layout

```
apps/api/        FastAPI backend
docs/            Meta setup, App Review, operations
docker-compose.yml
apps/web/        Next.js 15 dashboard (Overview + automations)
```

## Auth (Stage 3)

Signup, login and logout live at `/signup` and `/login`. Passwords are hashed
with scrypt (`apps/api/app/core/security.py`); the session is an opaque random
token whose SHA-256 digest is stored in `user_sessions`, sent as an HttpOnly,
SameSite=Lax cookie (Secure in production). Logout revokes the database row, so
a stolen cookie stops working immediately.

Every user owns their own `automations` rows. The API filters on the session
user, so one account can never read or write another account's settings or
counters. Admin endpoints (`/api/v1/admin/users`) require `role = admin`.

To create your first admin, put your email in `ADMIN_EMAILS` and sign up with
that email. Admins can promote or disable other users from the API; an admin
cannot demote or disable their own account.

## Dashboard

```bash
cd apps/web
npm install
npm run dev            # http://localhost:3000
```

It reads `/api/v1/auth/me`, `/api/v1/overview`, `/api/v1/automations` and
`/api/v1/status`, forwarding the browser session cookie. Toggles and
Approval/Auto modes persist in the database through a same-origin Next.js route
handler, so no CORS is required. See [apps/web/README.md](apps/web/README.md).

## Run it locally (no Docker needed)

```bash
cp .env.example .env      # then fill the two required secrets
python3 -m venv .venv
./.venv/bin/pip install -r apps/api/requirements.txt

cd apps/api
../../.venv/bin/alembic upgrade head
../../.venv/bin/uvicorn app.main:app --reload --port 8000
```

Open <http://localhost:8000/health> and <http://localhost:8000/docs>.

Generate the two required secrets:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

The app refuses to start if `SESSION_SECRET` is missing/short/placeholder or
`TOKEN_ENCRYPTION_KEY` is not a valid Fernet key. That is intentional: bad
configuration fails at boot, not during a live webhook.

Local development uses SQLite (`DATABASE_URL=sqlite+aiosqlite:///./djmanny.db`,
created in `apps/api`) so no database server is required. Postgres is used by
`docker-compose` and is mandatory when `APP_ENV=production`.

## Tests

```bash
cd apps/api
../../.venv/bin/pytest -q
```

55 tests cover: config fail-fast rules, token encryption, health/status
endpoints, schema creation, duplicate-webhook protection, automation toggles,
overview counters, signup/login/logout, hashed passwords, hashed session
tokens, expired/revoked/disabled sessions, per-user data isolation, admin RBAC,
and an actual `alembic upgrade head` against a fresh database.

## Run with Docker (Postgres + Redis)

```bash
cp .env.example .env      # fill secrets
docker compose up --build
```

The API container runs migrations then starts uvicorn on port 8000.

## Configuration

Every variable is documented in `.env.example`. Meta credentials are blank on
purpose — see [docs/META_SETUP.md](docs/META_SETUP.md). The platform reports
permission state honestly and never pretends a Meta permission is approved.
