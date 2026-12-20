# Web Backend Modernization

Use this reference when the system is a Django, FastAPI, Express, Rails, or
similar HTTP backend. Follow the skill's Challenge and decision matrix first.
This page is the *how*, not a mandate to migrate.

Work in risk order. Keep the existing app serving production traffic until
parity and the go/no-go gate say otherwise.

## 0. Hybrid / strangler-fig (default for a live system)

- [ ] The current app keeps the high-risk domain during transition.
- [ ] The new service starts with lower-risk slices: read-only catalog,
      reports, webhooks, sync, hardware agents.
- [ ] A proxy (Caddy, nginx, Envoy, or Cloudflare) routes by path or
      percentage so each endpoint can move independently.
- [ ] Both apps use the same database. Schema changes are
      **backward-compatible** (add columns/tables first; do not drop or
      rename until the old app is gone).
- [ ] The core of writes (orders, payments, account changes) moves last,
      after recorded parity.

## 1. Data and ORM

- [ ] Inventory every table, including `auth_*`, `django_*`, and M2M
      intermediate tables (or the equivalent in the source framework).
- [ ] Prefer generating entities from the *current* schema rather than
      redesigning on day one: `sea-orm-cli generate entity` (or the
      equivalent for SQLx / the chosen ORM).
- [ ] Preserve foreign keys, `ON DELETE` behavior, indexes, unique
      constraints, checks, and sequences.
- [ ] Rehearse on a copy of production: row counts and per-table checksums
      must match. Investigate any drift before cutover.
- [ ] Pay attention to time zones (`USE_TZ`), decimals, `JSONField`/JSONB,
      enums or choices, and implicit type coercions.
- [ ] If the verdict is `keep_optimize`, stop after indexes, query plans,
      and checksums prove the old schema is healthy — do not migrate data
      "just in case."

## 2. Auth and sessions

- [ ] If moving off Django, **verify existing password hashes in the new
      stack** (Django default: PBKDF2; use a compatible verifier such as
      the `pbkdf2` crate) so users are not force-reset.
- [ ] Replace session cookies with JWT (Loco provides this) or with
      server sessions in Redis, and document why.
- [ ] During coexistence: accept the old session cookie and mint the new
      token on first request, or force a logged-out re-login with a user
      visible notice. Silent auth breakage is a rollback condition.
- [ ] Map permissions, groups, and staff/superuser flags to roles.

## 3. Functional parity

- [ ] Map every route (`urls.py` or equivalent), view/ViewSet, serializer,
      and validation rule.
- [ ] Map signals (`post_save`, etc.) to model hooks or background jobs.
- [ ] Map management commands to Loco tasks (`cargo loco task`) or the
      chosen stack's job/CLI equivalent.
- [ ] Map middleware: CORS, CSRF, logging, rate limits, auth.
- [ ] Split by verdict: Loco + SeaORM for the application core; Axum for
      small high-traffic services and local agents.

## 4. Parity tests

- [ ] Capture real or fixture requests against the old app and replay them
      against the new one.
- [ ] Compare status, JSON (ignore key order and volatile timestamps), and
      database side effects.
- [ ] Prefer shadow traffic on migrated routes: duplicate requests to the
      new service, do not serve its response, log diffs.
- [ ] Load-test the critical endpoints on the same hardware class used in
      Stage 0.

## 5. Background jobs

- [ ] Map Celery, Django-Q, RQ, or Celery Beat to Loco workers and
      schedulers (or the Go/other equivalent).
- [ ] Jobs must be idempotent, with bounded retries.
- [ ] Plan for in-flight jobs at the moment of cutover (drain, replay, or
      dual-run).

## 6. Admin

- [ ] Keep the existing admin pointed at the shared database during
      transition, **or** build a new panel on the API (React, HTMX, or
      similar). Decide explicitly; "we'll get to admin later" is a hidden
      cost.
- [ ] Re-expose custom admin actions as protected endpoints.

## 7. Files, static, and media

- [ ] Store uploads on S3-compatible object storage, usually in front of a
      CDN, and keep existing public URLs or publish redirects.
- [ ] Validate size and content type. Use signed URLs for private files.
- [ ] Serve static assets from the CDN, not from the application binary.

## 8. Email

- [ ] Use the target stack's mailer (Loco + lettre, or equivalent) over
      SMTP or the existing provider.
- [ ] Port templates (Django templates → Tera, etc.) and compare rendered
      HTML on a fixture set.
- [ ] Keep the same From address and SPF / DKIM / DMARC configuration.

## 9. Deployment

- [ ] Re-measure binary or image size, idle RSS, and under-load RSS/CPU
      on the **same hardware class** the old app used. Do not assume a
      RAM win until it is measured.
- [ ] Typical Rust web binaries are small (often tens of MB) and idle RSS
      is often much lower than a multi-worker Python app, but database
      drivers, TLS, and frameworks vary — record the actual numbers.
- [ ] Run under systemd or a minimal container. Put configuration in the
      environment (for Loco, `config/*.yaml`) and keep secrets out of the
      repo.
- [ ] A public-facing tunnel or reverse proxy (for example cloudflared) is
      an operations choice, not a requirement of the rewrite.

## 10. Rollback

- [ ] Keep the old app deployable and pointed at the same database for the
      whole transition.
- [ ] No column or table drops until rollback is no longer needed.
- [ ] Traffic switches by route or percentage at the proxy so rollback is
      one change.
- [ ] Backup the database and rehearse restore before each cutover window.
- [ ] Write numeric rollback criteria in advance: error rate, p95, parity
      diffs, and (if payments exist) any double-charge event.

## FastAPI / Express / similar

The same checklist applies, with framework-specific substitutions (Pydantic
models instead of Django serializers, Starlette middleware, and whatever
auth library is in use). Hash-compatibility still matters: do not invalidate
every password unless Challenge accepted that cost.
