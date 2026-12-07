# One container = CommentPilot dashboard (Next.js) + CommentPilot API (FastAPI).
# Used by Render (see render.yaml) and any other Docker host.

# --- 1. build the Next.js dashboard -----------------------------------------
FROM node:20-bookworm-slim AS web
WORKDIR /web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci
COPY apps/web ./
# The dashboard talks to the API at request time, so no backend is needed here.
RUN npm run build

# --- 2. runtime: python + node ----------------------------------------------
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    NODE_ENV=production \
    HOSTNAME=0.0.0.0 \
    API_URL=http://127.0.0.1:8000

# Node runtime for the standalone Next.js server.
COPY --from=node:20-bookworm-slim /usr/local/bin/node /usr/local/bin/node

WORKDIR /app
COPY apps/api/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY apps/api/alembic.ini ./alembic.ini
COPY apps/api/alembic ./alembic
COPY apps/api/app ./app

# Standalone output: server.js + its own node_modules, plus static assets.
COPY --from=web /web/.next/standalone /web
COPY --from=web /web/.next/static /web/.next/static
COPY --from=web /web/public /web/public

COPY deploy/start.sh /start.sh
RUN chmod +x /start.sh

EXPOSE 8000 3000
CMD ["/start.sh"]
