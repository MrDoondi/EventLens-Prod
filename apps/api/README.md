# EventLens Final API

FastAPI app under `src/app`.

## Local

Compose bind-mounts this directory and runs `uvicorn --reload`.
Migrations: `make migrate` or API start with `RUN_MIGRATIONS=1` (entrypoint).

## Entrypoint

[`scripts/entrypoint.sh`](scripts/entrypoint.sh) optionally runs `alembic upgrade head` when `RUN_MIGRATIONS=1`, then `exec`s the container command (API or Celery worker).
