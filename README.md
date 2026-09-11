# EventLens (Final)

Production-oriented AI event photography platform.

**This directory is the only product codebase.** Parent `apps/` and legacy Django trees are reference-only.

## Stack

- **API:** FastAPI, SQLAlchemy 2, Alembic, Celery, Redis, Qdrant, S3-compatible storage
- **Web:** Next.js (App Router), TypeScript, Tailwind CSS
- **Local deps:** Postgres, Redis, Qdrant, MinIO (via Docker Compose)

## Quick start

```bash
cd EventLens_Final
cp .env.example .env
make up
```

| Service | URL |
|---------|-----|
| API health | http://localhost:8000/health |
| Web | http://localhost:3000 |
| MinIO console | http://localhost:9001 (`minio` / `minioadmin`) |
| Postgres (host) | `localhost:5434` |
| Redis (host) | `localhost:6380` |
| Qdrant (host) | http://localhost:6335 |

```bash
make logs        # follow logs
make down        # stop stack
make health      # curl /health and /ready
make api-shell   # shell in API container
make up-prod     # image-only api/web/worker (no bind mounts / no --reload)
```

## Production-style compose (Phase 8.3)

Local `make up` bind-mounts source and runs uvicorn `--reload` for development.

For a single-host trial closer to deploy:

```bash
cd EventLens_Final
cp .env.example .env   # then set secrets; see checklist below
make up-prod           # docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
make health
```

What changes vs local:

| Piece | Local (`make up`) | Prod-style (`make up-prod`) |
|-------|-------------------|-----------------------------|
| API / worker code | Bind-mounted | Image only |
| API server | `uvicorn --reload` | `uvicorn` (no reload) + `alembic upgrade head` on start |
| Web | `npm run dev` + bind mounts | Next standalone (`Dockerfile.prod`) |
| Data services | Postgres / Redis / Qdrant / MinIO | Same (point `STORAGE_*` at R2/S3 when ready) |

API still migrates when `RUN_MIGRATIONS=1` (set on the api service). Worker skips migrations.

## Layout

```
EventLens_Final/
  apps/api/     # FastAPI
  apps/web/     # Next.js
  phase.md      # implementation checklist
  AGENTS.md     # coding rules
  architecture.md
```

## Development phases

See [phase.md](phase.md). Complete one phase before starting the next.

## Face detection providers

| `FACE_DETECTION_PROVIDER` | Behavior |
|---------------------------|----------|
| `off` | Null embedder (CI-safe, no faces) |
| `hash` | Fake byte-hash embeddings — **not** real face match (tests only) |
| `insightface` | Real buffalo_l face recognition (default for local demos) |

Defaults for production-quality matching: `FACE_MATCH_SCORE_THRESHOLD=0.45`, `FACE_MIN_DET_SCORE=0.50`, `FACE_DET_SIZE=640`.

After changing the face provider or upgrading the vector payload, open each gallery and click **Re-index faces**. Old Qdrant vectors from `hash` or pre-uuid5 indexes will not match reliably.

InsightFace loads once per API/worker process (background warmup). Find-me runs detection off the event loop so other requests stay responsive during the first load.

## Phase 5 ops

```bash
make test    # API pytest in compose
make e2e     # smoke against running stack
make health  # /health + /ready
```

CI: [`.github/workflows/ci.yml`](.github/workflows/ci.yml) (mirrored at repo root as `eventlens-final-ci.yml`). The API job starts Postgres / Redis / Qdrant / MinIO, migrates, then runs the full suite (`pytest -q` with `FACE_DETECTION_PROVIDER=hash`), matching `make test`.

## Production checklist (Phase 8.2)

Before setting `APP_ENV=production`, the API refuses to start unless:

| Check | Required value |
|-------|----------------|
| `JWT_SECRET` | Strong secret (≥32 chars, no `change-me`, not a repeated character) |
| `NEXT_PUBLIC_APP_URL` | `https://your-domain` (not localhost) |
| `CORS_ORIGINS` | Your real HTTPS web origin(s), not only `http://localhost:3000` |
| `COOKIE_SECURE` | `true` on the web app behind HTTPS |
| Google OAuth (optional) | If client id/secret set → both `GOOGLE_OAUTH_REDIRECT_URI` (Drive) and `GOOGLE_AUTH_REDIRECT_URI` (studio login) must be HTTPS on your domain and listed in Google Cloud Console |
| Operator admin | Set `ADMIN_USERNAME` and `ADMIN_PASSWORD` (one login). Open `/admin` — not linked from the studio app. Password ≥12 chars in production. |

Guest phone OTP / Twilio is **not** required for this phase — leave `SMS_PROVIDER=console`. New galleries default OTP off; the studio OTP switch and guest phone wall are hidden until SMS is wired later.

## Hosted deploy runbook (S9)

Ops checklist for putting EventLens on a real domain. No shopping for a cloud vendor — use what you already know (VPS + Docker, or any host that runs Compose). Product features stay as-is.

### 1. Domain and TLS

1. Point DNS `A`/`AAAA` (or CNAME) at your host.
2. Terminate HTTPS (Caddy, nginx, Traefik, or a managed load balancer).
3. Proxy to web `:3000` and API `:8000` (or put both behind one origin with path routing).
4. Prefer one public origin for the app (e.g. `https://app.example.com`) so cookies stay same-site.

### 2. Environment (copy `.env.example` → `.env`)

Set these **before** opening signup:

| Variable | Production value |
|----------|------------------|
| `APP_ENV` | `production` |
| `JWT_SECRET` | Long random secret (≥32 chars; no `change-me`) |
| `NEXT_PUBLIC_APP_URL` | `https://your-domain` |
| `CORS_ORIGINS` | Same origin(s), HTTPS |
| `COOKIE_SECURE` | `true` |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | One operator login (≥12-char password). Visit `/admin` only — not linked in the studio UI |
| `FACE_DETECTION_PROVIDER` | `insightface` for real find-me; keep **workers** running |
| `SMS_PROVIDER` | `console` until Twilio/Msg91 is wired |

Optional but recommended when leaving local MinIO:

| Variable | Notes |
|----------|--------|
| `STORAGE_ENDPOINT_URL` | R2/S3 endpoint (e.g. `https://<account>.r2.cloudflarestorage.com`) |
| `STORAGE_ACCESS_KEY` / `STORAGE_SECRET_KEY` | Object-store credentials |
| `STORAGE_BUCKET` | Bucket name |
| `STORAGE_REGION` | e.g. `auto` (R2) or your S3 region |
| `STORAGE_USE_SSL` | `true` |
| `STORAGE_PUBLIC_ENDPOINT_URL` | Public/CDN base if objects are served via a different host |

Google (optional — leave blank to hide Continue with Google / Drive):

1. Create a **Web** OAuth client.
2. Authorized redirect URIs (both required if Google is enabled):
   - `https://your-domain/api/integrations/google/callback` (Drive)
   - `https://your-domain/api/auth/google/callback` (studio login)
3. Set `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`, and matching HTTPS `GOOGLE_*_REDIRECT_URI` values.

### 3. Bring the stack up

```bash
cd EventLens_Final
# edit .env for production values above
make up-prod
make health
```

Confirm:

- `https://your-domain` loads marketing / login
- `https://your-domain/admin` accepts the operator credentials
- Studio register creates a **Free** plan org
- Find-me works once workers + InsightFace are healthy

### 4. Backups

Minimum for a single-host deploy:

| Data | What to back up |
|------|-----------------|
| Postgres | Nightly `pg_dump` (or volume snapshot) of the `eventlens` DB |
| Object storage | Bucket versioning / lifecycle on R2/S3; if still on MinIO, snapshot the MinIO volume |
| Qdrant | Snapshot the Qdrant volume (or re-index galleries after restore) |
| Secrets | Store `.env` outside the repo (password manager / host secrets) — never commit it |

Restore drill once: dump → wipe → restore → `make health` → login as operator and one studio.

### 5. Day-2 ops

- **Workers:** Celery worker must run for photo processing and face indexing (`make up-prod` includes it).
- **Re-index:** After changing face provider or restoring Qdrant empty, open each gallery → **Re-index faces**.
- **Plans:** Upgrade studios under `/admin` (Free → Starter / Professional / Enterprise). Suspend with the Active toggle; delete only with typed name confirmation.
- **Guest HD ZIP** stays off for hosted v1 (watermarked web ZIP only).
- **Rotate** `JWT_SECRET` / admin password only with a planned restart (sessions invalidate).

### 6. Do not

- Ship with `APP_ENV=development` or localhost Google redirect URIs
- Link `/admin` from marketing or the studio sidebar
- Rely on MinIO defaults (`minio` / `minioadmin`) on a public host
- Expect email/password “forgot password” (not built); Google login or operator reset path is the workaround for v1
