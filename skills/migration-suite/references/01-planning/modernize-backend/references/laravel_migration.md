# Laravel (PHP) <-> Go / Rust Migration Playbook

> **PHP / Laravel -> Rust deep dive:** for the incremental strangler-fig phases (baseline judge, compute, jobs, read endpoints, writes, cutover), PHP -> Rust paradigm traps (request lifecycle, type juggling, empty array vs object, dates, sessions), Laravel-for-Rust gotchas, and CodeIgniter 3/4 -> Rust, see [php_to_rust_migration.md](php_to_rust_migration.md).

Use this guide when evaluating or planning a migration from **Laravel (PHP)** to **Go** or **Rust** (or the reverse: moving an over-engineered Go/Rust CRUD service back to Laravel when product velocity matters more than raw throughput).

## Step 1: Always Evaluate All Three Paths (Mandatory Counter-Proposal)

Before recommending a rewrite, compare all three paths against measured bottlenecks:

### Path A: Optimize Laravel in Place (Default Counter-Proposal)
- **Runtime:** Laravel Octane with **FrankenPHP** or **Swoole** (eliminates per-request framework boot overhead).
- **PHP & Framework:** OPcache with preload, `config:cache`, `route:cache`, `view:cache`, `event:cache`.
- **Database & N+1:** Enable `Model::preventLazyLoading()` in staging, add missing composite indexes, replace heavy Eloquent hydration on hot read endpoints with Query Builder / raw SQL + DTOs.
- **Caching & Queues:** Redis for sessions/cache/locks, tune **Laravel Horizon** supervisor pools and queue isolation.
- **Choose Path A if:** The real bottleneck is N+1 queries, missing indexes, or PHP-FPM boot time, and the team already ships fast in Laravel.

### Path B: Hybrid Strangler-Fig (Recommended for Active SaaS)
- Keep **Laravel** as the **control plane**: admin panels (Filament/Nova), Blade/Inertia/Livewire UI, Sanctum/Fortify auth, billing, and low-traffic CRUD.
- Extract **hot paths** (high-concurrency APIs, webhook ingestion, realtime WebSockets, PDF/report generation, heavy background workers) into **Go** (`Chi + sqlc + River`) or **Rust** (`Axum + SQLx + Tokio`).
- Connect via reverse proxy routing (path/host split) and a shared contract (Postgres expand-contract schema, Redis, or HTTP/gRPC with contract tests).
- **Choose Path B if:** 10-20% of endpoints drive 80%+ of CPU/memory/latency, and you cannot freeze product features for months.

### Path C: Full Rewrite to Go or Rust
- **Rust full-stack (`Loco.rs`):** Closest mental model to Laravel (MVC conventions, CLI generators, SeaORM, background workers, mailers) built on Axum + Tokio. Best when you want Rails/Laravel ergonomics with Rust performance.
- **Rust explicit (`Axum + SQLx + Tower`):** Compile-time SQL verification, minimal abstraction, predictable latency. Best for API-first backends and high-assurance services.
- **Go pragmatic (`Chi` or `Echo` + `sqlc` + `River`):** Fast team onboarding, simple concurrency, single static binary, Postgres-native transactional queues. Best when delivery speed and operational simplicity outweigh eliminating GC pauses.
- **Reverse direction (Go/Rust -> Laravel):** Consider moving a CRUD/admin/SaaS service *to* Laravel when a team spends more time rebuilding auth, admin panels, validation, and migrations than shipping product value, and traffic fits comfortably on Octane + Postgres.

## Step 2: Non-1:1 Laravel Concept Mapping (Four-Bucket Classification)

Classify every Laravel capability in the codebase using the four-bucket matrix:

| Laravel Capability | Bucket | Go Target (`Chi + sqlc + River`) | Rust Target (`Loco.rs` or `Axum + SQLx`) | Notes & Pitfalls |
| --- | --- | --- | --- | --- |
| **Eloquent ORM, Scopes, Relations** | Bucket 2 (Redesign) | `sqlc` (typed SQL -> Go structs) + explicit repository methods | `SQLx` (compile-time checked SQL) or `SeaORM` (in `Loco.rs`) | Do not replicate Active Record magic; make queries and joins explicit to eliminate N+1 at compile time. |
| **Eloquent Observers & Model Events** | Bucket 2 (Redesign) | Explicit service-layer calls or transactional outbox | Explicit domain service functions or typed event dispatch | Hidden lifecycle hooks on `save()` cause subtle bugs during dual-write/strangler-fig. |
| **Queues & Laravel Horizon** | Bucket 2 / Bucket 3 (Gap: Horizon UI) | `River` (Postgres transactional jobs) or `Asynq` (Redis) | `apalis`, `Loco` workers, or Postgres-backed job runner | **Gap:** Horizon's built-in dashboard has no 1:1 drop-in. Decide explicitly: River UI, Prometheus + Grafana, or keep Horizon on Laravel during strangler-fig. |
| **Sanctum / Passport / Fortify / Spatie Roles** | Bucket 2 (Redesign) | Explicit JWT/session middleware + OIDC/OAuth2 (`fosite`) + typed RBAC/Casbin | `tower-sessions` / `axum-login` / `oauth2` + typed extractor guards | Verify token format compatibility if Laravel and the new service must share active user sessions during cutover. |
| **Middleware & Service Providers (IoC Container)** | Bucket 2 / Bucket 4 (Do not port container) | `net/http` middleware chains + explicit constructor DI in `main.go` | `tower::Layer` middleware + `axum::extract::State<Arc<AppState>>` | **Bucket 4:** Do not build a runtime reflection/service-locator container in Go or Rust; compile-time wiring is simpler and safer. |
| **Blade / Inertia / Livewire** | Bucket 1 (SPA/Inertia) or Bucket 3 (Livewire gap) | Serve API + SPA, or Go Inertia adapter; **Livewire has no 1:1 equivalent** | Serve API + SPA, or `Askama`/`Maud` templates; **Livewire has no 1:1 equivalent** | **Livewire gap:** Choose explicitly between keeping Laravel for UI (strangler-fig), HTMX/Datastar, or a React/Vue SPA. |
| **Migrations & Seeders** | Bucket 1 (Direct) | `goose`, `golang-migrate`, or `atlas` | `sqlx migrate` or `sea-orm-migration` | During strangler-fig, assign **one** schema owner and use expand-contract migrations so both stacks stay compatible. |
| **Task Scheduler (`schedule:run`)** | Bucket 2 (Redesign) | `River` periodic jobs, `robfig/cron`, or K8s CronJob | `tokio-cron-scheduler`, K8s CronJob, or systemd timer | Explicitly replace `withoutOverlapping()` and `onOneServer()` with a distributed lock (Postgres advisory lock or Redis lock). |
| **Events, Listeners & Broadcasting (Reverb/Pusher)** | Bucket 2 (Redesign) | Transactional outbox + `coder/websocket` / Centrifugo / NATS | Transactional outbox + `axum::extract::ws` / NATS | Native Go/Rust WebSockets handle orders of magnitude more concurrent connections per node (Bucket 4 native gain). |
| **Form Requests & Validation Rules** | Bucket 1 / Bucket 2 | Struct tags (`go-playground/validator`) or explicit `Validate()` methods | `serde` + `validator` / `garde` + newtypes (parse, don't validate) | Preserve exact HTTP 422 JSON error payload shape if existing frontend/mobile clients depend on Laravel's `{ message, errors }` contract. |

## Step 3: Cutover & Parity Guardrails for Laravel Migrations

1. **Contract parity:** Snapshot Laravel's JSON response shapes (including 422 validation errors, pagination metadata, and ISO-8601 date formats) before rewriting any endpoint.
2. **Session/auth coexistence:** If running hybrid strangler-fig, standardize on stateless JWTs or a shared Redis session/token introspection contract before routing traffic.
3. **Database ownership:** Never run two competing migration histories against the same tables without expand-contract discipline.
4. **Shadow traffic:** Replay production read traffic against the new Go/Rust endpoint and diff status codes, headers, payloads, and p95/p99 latency before shifting writes.
