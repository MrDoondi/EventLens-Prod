# EventLens Final — Agent Rules

Treat this tree as production software.

## Scope

- Write code **only** under `EventLens_Final/`.
- Do not modify parent `apps/`, legacy Django, or root monorepo product code.
- Follow [phase.md](phase.md). Do not skip ahead.

## Architecture

```
API routes → Services → Repositories → Database
```

- Business logic lives in **services** only.
- Repositories talk to the DB only.
- API routes stay thin.
- Prefer provider ports (storage, queue, vectors, email, rate limit) selected by env.

## Stack (locked)

- FastAPI + SQLAlchemy 2 + Alembic
- Celery + Redis (`photo`, `face` queues)
- Qdrant + InsightFace (null embedder in tests)
- S3-compatible storage (MinIO local, R2 later)
- Next.js App Router + TypeScript + Tailwind
- httpOnly cookie BFF for auth

## Frontend

- UI/UX follows [`.cursor/rules/ui-design.mdc`](.cursor/rules/ui-design.mdc).
- Pull shadcn / Magic UI OSS / 21st MCP, then restyle to the homepage cinematic palette. Do not invent primitives.
- Craft phases are **one page at a time** (UI-0 foundation → UI-8 guest). Stop after each page.
- Motion: `motion` only. No GSAP, Spline, or Three.js.

## Coding standards

- Keep implementations simple; no premature abstraction.
- Fail fast on missing production secrets.
- Multi-replica safe: no process-local rate limits or sessions as source of truth.
- Cross-tenant access → 404.
- Never echo OTPs in API responses.
- Never serve gallery media via world-readable local `/uploads` in production config.

## Workflow

1. Read existing code in this tree.
2. Implement only the current phase.
3. Add/adjust tests for the phase.
4. Check off items in `phase.md` when exit criteria pass.
