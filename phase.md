# EventLens_Final — Phase Checklist

Update this file as phases complete. Do not start the next phase until the current exit criteria pass.

## Phase 0 — Scaffold + docs
- [x] `phase.md` checklist created
- [x] `README.md`, `AGENTS.md`, `architecture.md`
- [x] Monorepo: `apps/api`, `apps/web`
- [x] `docker-compose.yml`, `Makefile`, `.env.example`, `.gitignore`
- [x] Compose: api, web, worker, postgres, redis, qdrant, minio
- [x] `GET /health` and `GET /ready` stubs
- [x] Phase 0 exit: compose + health OK

## Phase 1 — Foundation ports + models
- [x] Config (pydantic-settings)
- [x] Provider ports: Storage, RateLimiter, Email, VectorStore
- [x] Models + Alembic 0001
- [x] Celery skeleton (photo/face queues)
- [x] Exceptions + request logging middleware

## Phase 2 — Auth + RBAC + web session
- [x] Register bootstrap (org + owner)
- [x] Login / opaque refresh / logout revoke
- [x] Redis rate limits
- [x] RBAC dependencies
- [x] Next BFF cookies + dashboard middleware
- [x] Login + register pages

## Phase 3 — Events / galleries / photos + pipeline
- [x] Event + Gallery CRUD (org-scoped)
- [x] Quotas
- [x] Upload → MinIO → Celery process → ready
- [x] Signed URLs
- [x] Dashboard UI (events, upload, grid)

## Phase 4 — Face index + public/guest find-me
- [x] Face indexing → Qdrant
- [x] Public APIs + find-me + rate limit
- [x] Null embedder for CI
- [x] Guest privacy portal + share/QR
- [x] Production harden: threshold 0.45, min det_score, det_size, uuid5 replace, face_count observability
- [x] Guest UX (no ops leaks) + InsightFace model volume + reindex guidance

## Phase 5 — Code harden
- [x] CORS + cookie flags
- [x] Structured logs + request_id
- [x] Face engine warmup (API + worker) + non-blocking find-me inference
- [x] CI workflow
- [x] E2E script

> Phase 5 exit: `/health` + `/ready` OK; CORS allows web origin; cookies secure in prod; JSON request logs with `request_id`; first find-me does not freeze other API requests; CI green; `make e2e` passes against local compose.

## Phase 5 closeout (before Phase 6)
- [x] `phase.md` UI-0 aligned with cinematic palette + Base UI toast (not Sonner)
- [x] CI runs `test_phase5_harden.py` (CORS, request_id, JSON logs, warmup noop)
- [x] Production JWT fail-fast (reject placeholder secrets when `APP_ENV=production`)
- [x] Web Dockerfile: `.npmrc` + lockfile + `npm ci`

## Phase 5.5 — Premium UI (one page at a time)
- [x] **UI-0** Foundation: design rules, shadcn + Magic UI registry, cinematic dark tokens (one palette), Geist + Fraunces, Providers (Query + Base UI Toaster + Tooltip), `motion` + form deps — no page rewrite
- [x] **UI-1** `/` landing — cinematic hero, Magic UI bento / MagicCard / DotPattern, Open studio + guest link CTAs
- [x] **UI-2** `/login` — studio AuthShell, RHF+Zod, honor `?next=`, toast/field errors
- [x] **UI-3** `/register` — same AuthShell + RHF+Zod as login; register → dashboard
- [x] **UI-4** `/dashboard` — studio Sidebar shell (Overview + Events + Sign out, mobile Sheet), overview metrics + empty
- [x] **UI-5** `/dashboard/events` — event cards, create Dialog (RHF+Zod), empty + skeleton
- [x] **UI-6** `/dashboard/events/[eventId]` — breadcrumbs, public Switch, gallery cards + create Dialog, empty
- [x] **UI-7** `/dashboard/galleries/[galleryId]` — GuestAccess (QR), FaceHealth, Upload, grid + lightbox + delete confirm
- [x] **UI-8** `/guest/galleries/[galleryId]` — cinematic find-me, camera oval, search pulse, staggered results + lightbox

> Phase 5.5 complete. Stop after each UI phase until signed off. Do not start Phase 6 product features during UI craft.

## Phase 6 — Product depth (one slice at a time)

Build in this order. Stop after each slice until signed off. Passcode is deferred (phone OTP is the guest gate).

- [x] **6.1 Guest phone OTP** — unlock `/guest/galleries/[id]` before camera; SMS console locally, Msg91/Twilio later; store verified guests + notify opt-in; studio toggle `require_guest_otp`
- [x] **6.2 Branding** — org logo upload in studio; guest portal shows org name + logo
- [x] **6.3 Watermark** — guest web derivatives marked with logo/text; originals unmarked; studio toggle
- [x] **6.4 Multi-select ZIP** — watermarked / web sizes
- [x] **6.5 HD request** — originals; uses verified phone from 6.1
- [~] **6.6 QR scanner** — deferred (phone camera scans printed studio QR)
- [x] **6.7 Google Drive import** — photographer ingest
- [ ] **6.8 Passcode** (deferred) — shared PIN only if photographers ask after OTP

> 6.1 exit: public gallery with OTP on requires phone verify before find-me; OTP never in API JSON; console SMS in dev; Redis rate limits; guest httpOnly session cookie via BFF; studio can toggle require_guest_otp; tests green.

> 6.2 exit: studio `/dashboard/settings` uploads/removes org logo (MinIO key in `organizations.logo_url`); `/auth/me` + public gallery return signed logo URL + org name; guest header shows branding; tests green.

> 6.3 exit: `photos.web_key` display derivative; `galleries.watermark_enabled`; public find-me/lightbox uses web (not original); toggle reprocesses without re-indexing faces; tests green.

> 6.4 exit: `POST /public/galleries/{id}/download-zip` packs web (else thumb) derivatives for selected IDs; guest session + rate limit; guest UI multi-select + download; originals never in ZIP; tests green.

> 6.5 exit: `POST /public/galleries/{id}/download-hd-zip` packs unmarked `storage_key` originals; verified guest session always required (even if OTP gate off); guest UI Download HD + phone verify path; no payments; tests green.

> 6.7 exit: OAuth connect stores encrypted refresh token on org; studio gallery Drive card lists folders + imports images via Celery into existing photo pipeline; redirect URI BFF callback; tests green.

## Phase 7 — Studio hygiene (one slice at a time)

Build in this order. Stop after each slice until signed off.

- [x] **7.1 Delete event / gallery** — studio confirm UI; purge MinIO keys + Qdrant face vectors before DB cascade
- [x] **7.2 Edit event** — create + edit title/type/dates; gallery rename (slug unchanged)
- [x] **7.3 Event status** — align `draft | active | completed | archived` with publish/archive
- [x] **7.4 Quota meter** — usage on `/organizations/me` + studio meter (upload already 402s)
- [x] **7.5 Drive on Settings** — connect/disconnect on `/dashboard/settings` (not only gallery card)

> 7.1 exit: `DELETE /events/{id}` and `DELETE /galleries/{id}` remove photo storage keys + face vectors before cascade; studio event/gallery pages have confirm dialogs and redirect after delete; tests green.

> 7.2 exit: create event sets type + dates; event detail can edit title/type/dates; gallery studio can rename title (slug unchanged); PATCH validates end ≥ start; tests green.

> 7.3 exit: publish → `active`, unpublish active → `draft`; archive unpublishes event+galleries (files kept); mark completed supported; gallery auto-publish sets event `active`; overview draft count is real; tests green.

> 7.4 exit: `/organizations/me` + `/auth/me` return photos/storage used + plan limits; overview + settings show quota bars; upload still 402s at limit; tests green.

> 7.5 exit: Settings hosts Google Drive connect/disconnect; gallery card imports when connected (or links to Settings); OAuth return_to settings; not-connected errors point to Settings; tests green.

## Phase 8 — Production readiness (OTP later)

SMS/Twilio/WhatsApp deferred. Build one slice at a time; stop for sign-off.

- [x] **8.1 Guest path without live OTP** — default OTP off; studio/guest OTP UI hidden; HD ZIP without phone when OTP off
- [x] **8.2 Production env contract** — fail-fast CORS / HTTPS app URL / Google redirect; README checklist
- [x] **8.3 Deploy compose** — no-reload image profile + migrate on start
- [x] **8.4 CI matches `make test`** — full API pytest in CI

> 8.1 exit: new galleries default OTP off; existing galleries backfilled off; guest portal skips phone wall; HD ZIP uses the same public-gallery gate as web ZIP when OTP is off; OTP code kept behind flags for later SMS.

> 8.2 exit: `APP_ENV=production` rejects demo JWT, localhost-only CORS, non-HTTPS/local app URL, and localhost Google redirect when OAuth is configured; `.env.example` + README checklist; tests green.

> 8.3 exit: `docker-compose.prod.yml` clears bind mounts; API runs migrations then uvicorn without `--reload`; web uses standalone `Dockerfile.prod`; `make up-prod` / README documented; Suspense wrappers so Next prod build passes.

> 8.4 exit: CI runs Postgres + Redis + Qdrant + MinIO, `alembic upgrade head`, then full `pytest -q` with `FACE_DETECTION_PROVIDER=hash` (same as `make test`); web lint + tsc.

## Self-serve v1 (no payments)

One slice at a time; stop for sign-off. Payments deferred. Admin + Free-by-default later (S8).

- [x] **S1 Guest results** — show all find-me matches (no 12-slice); ZIP/HD cap 50
- [x] **S2 Guest HD off** — public HD ZIP blocked; guest UI hides HD
- [x] **S3 Link expiry** — `guest_expires_at`; public 404 after
- [x] **S4 Nested Drive** — recursive import depth 3; picker shows nested paths
- [x] **S5 Google studio login** — openid signup/signin
- [x] **S6 Privacy / terms** — pages + guest face-use copy
- [ ] **S7 Delete studio** — owner purge org (skipped for now)
- [x] **S8 Free + admin** — Free signup; hidden `/admin` single operator login
- [x] **S9 Deploy runbook** — domain, R2/S3, backups, operator admin env

> S1 exit: guest grid shows every match returned by the API; “Showing N matches”; ZIP request body max 50; pack loops use `FACE_MATCH_LIMIT`; tests green.

> S2 exit: `GUEST_HD_ZIP_ENABLED=False` → public `/download-hd-zip` returns 403 `hd_not_available`; guest UI only offers watermarked web ZIP; packing code kept behind the flag; tests green.

> S3 exit: `galleries.guest_expires_at`; public APIs 404 after expiry (studio GET still works); Guest access card date + clear; tests green.

> S4 exit: `list_drive_images` recurses folders to depth 3 (skips shortcuts); honors `max_files`; `list_drive_folders` returns nested `path`/`depth`; Drive import picker shows nested paths; mocked listing tests green.

> S5 exit: `accounts.google_sub` + nullable `password_hash`; `/auth/google/*` openid (separate from Drive); new Google → Free org via `/register/google`; email link on first Google login; Continue with Google on login/register; Drive OAuth unchanged; tests green.

> S6 exit: `/privacy` and `/terms` live with face-use copy; footer links on marketing + auth; guest portal shows face-use line under camera with Privacy link.

> S8 exit: email/password register is Free (500 photos); hidden `/admin` with one env username/password; studio JWT → 404 on admin APIs; operator can set plan + suspend; tests green.

> S9 exit: README Hosted deploy runbook covers domain/TLS, production env, Google URIs, R2/S3, Postgres/Qdrant backups, `make up-prod`, operator admin; `.env.example` annotated; no new product features.
