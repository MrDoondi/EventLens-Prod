# EventLens Final — Architecture

## Layers

```
Clients (Photographer / Guest)
        ↓
Next.js BFF (httpOnly cookies)
        ↓
FastAPI (thin routers)
        ↓
Services (business rules, quotas, tenancy)
        ↓
Repositories / Ports (DB, Redis, S3, Qdrant, Celery)
```

## Domain

```
Organization
  └── Account (owner | admin | photographer | editor)
  └── Event
        └── Gallery (is_public, …)
              └── Photo (uploaded → processing → ready | failed)
```

Face vectors live in **Qdrant** with payload `{org_id, gallery_id, photo_id, face_index, det_score, bbox}`.
Point IDs are deterministic `uuid5(eventlens:face:{photo_id}:{face_index})` via `replace_photo_faces`.

## Pipelines

### Photo

1. Validate upload  
2. Store original (S3/MinIO)  
3. Insert Photo `uploaded`  
4. Celery `process_photo` → derivatives → `ready`  
5. Enqueue `index_faces` → quality filter → replace Qdrant vectors → set `face_count` / `faces_indexed_at`

### Find-me (Phase 4+)

1. Validate selfie  
2. Filter by `FACE_MIN_DET_SCORE`, embed best face (`det_score`)  
3. Qdrant search filtered by `gallery_id` (`FACE_MATCH_SCORE_THRESHOLD`, default 0.45)  
4. Return ranked READY photos (rate-limited)

Public surfaces require **both** event and gallery `is_public=true`. Guest portal loads metadata only until find-me succeeds.

### Guest phone OTP (Phase 6.1)

When `gallery.require_guest_otp` is true (default for new galleries):

1. Guest opens `/guest/galleries/{id}`
2. Enters phone → `POST /public/.../otp/request` (SMS via `SMS_PROVIDER`, console locally)
3. Verifies code → opaque Redis session + httpOnly BFF cookie (`eventlens_guest_{id}`)
4. Find-me / public photos require `X-Guest-Session`
5. Verified phones stored in `gallery_guests` with `notify_opt_in` for later “new photos” messages

OTP codes are never returned in API JSON.

### Branding (Phase 6.2)

Photographers upload an org logo under `organizations/{org_id}/branding/…` (MinIO). The DB stores the storage key in `organizations.logo_url`; APIs return a short-lived signed URL. Public gallery payloads include `organization_name` + `organization_logo_url` for the guest portal header.

### Watermark (Phase 6.3)

`process_photo` builds:
- `thumbnail_key` — small preview
- `web_key` — guest display JPEG (long edge ≤ 1920), watermarked when `gallery.watermark_enabled` (logo if set, else studio name)

Originals in `storage_key` stay unmarked (face index + future HD). Public/guest `PhotoOut.url` prefers `web_key` over the original. Toggling watermark re-enqueues processing with `index_faces=False`.

### Face providers

`FACE_DETECTION_PROVIDER`: `off` | `hash` | `insightface`

Knobs: `FACE_MATCH_SCORE_THRESHOLD`, `FACE_MIN_DET_SCORE`, `FACE_DET_SIZE`, `FACE_EMBEDDING_DIMENSION`.

## Providers

| Port | Local | Production later |
|------|-------|------------------|
| Storage | MinIO | Cloudflare R2 |
| Queue | Redis + Celery | same |
| Vectors | Qdrant container | Qdrant on host |
| Rate limit | Redis | same |
| Email | console | SMTP / Resend |

## Security baseline

- Opaque refresh tokens (revocable)
- Redis rate limits
- Org isolation on every query
- Signed media URLs
- No unauthenticated org listing
- CORS allow-list (`CORS_ORIGINS`)
- BFF cookies: `httpOnly`, `sameSite=lax`, `secure` in production / `COOKIE_SECURE=true`
- JSON request logs with `X-Request-ID` / `request_id`
- InsightFace warmed at API/worker startup; find-me detection runs in a worker thread
