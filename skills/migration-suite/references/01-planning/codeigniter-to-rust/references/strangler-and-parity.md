# Strangler-Fig Rollout, Coexistence, Security & Cutover (CodeIgniter -> Rust)

Applies to both CI3 and CI4. Use version-specific names from the matching reference only.

## 1. Incremental rollout behind Caddy or Nginx

Run PHP-FPM (CodeIgniter) and the Rust service side by side behind one reverse proxy. Move traffic route by route; each step must pass the public-surface parity judge on staging and shadow traffic before production.

| Phase | Move to Rust | Why this order |
| --- | --- | --- |
| 0. Proxy in front | Nothing (proxy forwards all to PHP) | Establishes one entry point and routing control |
| 1. Read-only GETs | Public listings, detail pages, read APIs, health checks | Lowest risk; easy to compare responses |
| 2. Workers / cron | Background jobs, `spark` commands, crontab-triggered controllers | No user session coupling; verify idempotency |
| 3. Write endpoints | POST/PUT/PATCH/DELETE, forms, uploads, checkout | Needs shared sessions, CSRF and single-writer rules |
| 4. Authenticated UI | Login, admin, account pages | Hardest coexistence: sessions, redirects, flash data |
| 5. Decommission PHP-FPM | Remaining routes | Only after Go/No-Go and user approval |

Example Caddy routing (illustrative):

```caddyfile
app.example.com {
    @rust path /api/products /api/products/* /healthz
    reverse_proxy @rust 127.0.0.1:8080
    reverse_proxy 127.0.0.1:9000   # or php_fastcgi to PHP-FPM
}
```

Example Nginx routing (illustrative):

```nginx
location ~ ^/api/products(/|$) { proxy_pass http://127.0.0.1:8080; }
location ~ \.php$ { fastcgi_pass unix:/run/php/php-fpm.sock; include fastcgi_params; }
```

Rules: keep a per-route rollback (switch the route back to PHP), log which backend served each request, and mirror a copy of read traffic to Rust (shadow) to compare responses before switching.

## 2. Shared sessions, cookies and CSRF during hybrid operation

- **Read legacy sessions:** CI3 DB sessions live in `ci_sessions`; file sessions live under `sess_save_path`. Payloads use PHP session serialization (`key|serialized_value;`). Redis sessions store the same serialized payload under a key derived from the session ID. A Rust reader must parse this format or the app must migrate sessions first.
- **Unify on Redis or JWT:** preferred path. Move CodeIgniter to a Redis session handler (supported by CI3 and CI4) with a documented payload format, or switch APIs to bearer tokens. Then both stacks read one store.
- **Cookies:** match session cookie name (CI default `ci_session`), `Path`, `Domain`, `Secure`, `HttpOnly`, `SameSite`, and expiry. If CI encrypts session cookies, Rust must not try to decode them without the same scheme; migrate instead.
- **Login/logout:** whichever stack handles login must write sessions the other can read; logout must destroy the shared session.
- **CSRF:** keep the same token field and cookie names and the same failure status. For cookie-authenticated writes served by Rust, validate the legacy token or issue a compatible one. Stateless APIs with bearer tokens are exempt, as in CodeIgniter's `csrf_exclude_uris` / filter exceptions.
- **Flash data:** if redirects between PHP and Rust pages rely on flash messages, store them in the shared session.

## 3. Shared database coexistence

- **One schema owner.** Only one stack applies migrations at a time.
- **Zero-downtime schema rules:** expand-contract only. Add nullable columns or new tables first, deploy readers/writers that tolerate both shapes, backfill in batches, then remove old columns after both stacks stop using them.
- **Avoid dual-writer races:** assign each table (or each write use case) to one owning stack. If both must write temporarily, use DB constraints, unique keys, transactions with row locks (`SELECT ... FOR UPDATE`) or optimistic version columns, and idempotency keys for retries.
- **Money and decimals (POS/billing):** use `DECIMAL` columns and `rust_decimal::Decimal`; never `f32`/`f64`. Match rounding mode and scale used by PHP (`round()`, `number_format()`, BCMath) and compare totals in the parity judge to the cent.
- **Timestamps and timezones:** agree on UTC vs local storage; MySQL `TIMESTAMP` converts by session timezone, `DATETIME` does not.
- **Charset/collation:** keep `utf8mb4` and the same collation so comparisons and unique constraints behave identically; watch case-insensitive collations used for login lookups.
- **IDs:** preserve auto-increment or UUID formats exposed in URLs and APIs.

## 4. Security audit checklist

- [ ] **CSRF:** protection enabled for cookie-authenticated writes; exclusions limited to stateless APIs; token names and failure responses unchanged.
- [ ] **SQL injection:** every legacy raw query, raw `where`/`select` fragment and string-concatenated SQL listed and replaced by bound parameters in Rust.
- [ ] **File uploads:** path traversal blocked (no user-controlled paths, reject `..` and separators); content checked by magic bytes; size limits; files stored outside web root or in object storage; no executable uploads.
- [ ] **Session fixation/hijacking:** session ID regenerated on login and privilege change; `Secure`, `HttpOnly`, `SameSite` set; logout invalidates server-side session.
- [ ] **Auth and authorization:** every `MY_Controller` constructor check, hook, or filter reproduced as middleware; no route loses its guard during proxy re-routing; permission checks for Shield groups/permissions preserved.
- [ ] **Debug leakage:** CI3 debug output / profiler and CI4 debug toolbar disabled in production; `.env`, `writable/`, `system/` and backups not served; no stack traces in responses.
- [ ] **Route leakage:** implicit controller routing and auto-routing do not expose internal methods; CLI-only endpoints not reachable over HTTP.
- [ ] **Output escaping:** server-rendered templates escape by context (HTML, attribute, JS, URL).
- [ ] **Secrets:** credentials only in environment/secret stores; never committed or logged.
- [ ] **Rate limiting and brute-force protection** preserved for login and password reset.
- [ ] Run the suite's `migration-security-review` / `security-audit` playbooks before cutover.

## 5. Go/No-Go cutover checklist

**Go only if all are true:**

- [ ] Parity judge passes for every route in the wave (status, headers, cookies, redirects, JSON/HTML shape, validation errors).
- [ ] Performance meets the agreed thresholds versus baseline (p50/p95/p99, error rate, memory), measured with the same load profile.
- [ ] Sessions, CSRF and auth verified across both stacks with real login/logout/expiry flows on staging.
- [ ] Data checks: row counts, checksums or reconciliation for money totals; no dual-writer conflicts observed.
- [ ] Background jobs and cron run exactly once and are idempotent.
- [ ] Security checklist passed; findings fixed or explicitly accepted by the user.
- [ ] Observability in place: logs, metrics, traces, alerts per backend.
- [ ] Rollback rehearsed: proxy route switch back to PHP tested, DB changes backward compatible.
- [ ] User explicitly approves the cutover; production proxy/DNS/deploy changes are performed by the user.

**No-Go / hold hybrid if:** parity diffs remain unexplained, session coexistence fails, schema changes are not backward compatible, or rollback was not rehearsed. Keep the hybrid state, fix, and re-run the judge.

**After cutover:** monitor through an agreed bake period, keep PHP-FPM available but idle for rollback, then decommission PHP, remove legacy routes and update cron entries, and record lessons learned.
