# Operations

## Daily / automatic jobs (added with the worker in later stages)

- Refresh Instagram long-lived tokens expiring within 7 days.
- Poll recent comments as a fallback for missed webhooks.
- Reset per-account daily send counters.
- Roll up analytics.

## When Instagram returns errors

| Response | Meaning | Action |
|---|---|---|
| 401 | token invalid/revoked | mark account `needs_reauth`, pause automations, ask owner to reconnect |
| 403 | missing permission | re-check scopes, show which permission is pending |
| 429 | rate limited | exponential backoff, trip the account circuit breaker |
| 5xx | Meta outage | retry with backoff, never duplicate a send |

## Backup and data

- Postgres volume `pgdata` in docker-compose. Use `pg_dump` on a schedule.
- `TOKEN_ENCRYPTION_KEY` loss means stored tokens cannot be decrypted; accounts
  must reconnect. Store the key in a secret manager, not only in `.env`.
- Audit log rows are append-only by convention; never edit them.

## Rotation

1. Generate new secret/key.
2. Deploy with both old and new where supported (Fernet MultiFernet), otherwise
   plan for re-consent.
3. Revoke the old value at the provider.

## Health

`GET /health` returns 200 when the database answers, 503 otherwise.
`GET /api/v1/status` reports configuration and permission state without secrets.
