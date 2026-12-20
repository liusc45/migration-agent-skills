# Backend, API, Data & RPC Playbooks (Rust)

Curated implementation and day-2 maintenance guides. Check resolved versions and enabled features before applying version-specific syntax.

---

## 1. Axum + SQLx (Thin, Explicit Web APIs)

*Target fit:* Microservices, REST/JSON APIs, webhooks, BFFs, and high-throughput backends needing explicit SQL and Tower middleware. *(Framework selection lives in Layer 01 `framework_selector.md`.)*

### Day-2 maintenance & adding a new feature
- **Layout:** Keep flat feature modules (`src/routes/<feature>.rs`, `src/domain/<feature>.rs`, `src/db/`, `src/error.rs`, `src/state.rs`). Expose `pub fn router(state: AppState) -> Router` from `lib.rs` so integration tests and `main.rs` share the exact app.
- **Adding an endpoint:**
  1. Only for schema changes, add a backward-compatible SQL migration under `migrations/` (`sqlx migrate add <name>`).
  2. Add the handler and any required wire types in `src/routes/<feature>.rs`.
  3. Mount it on the feature's sub-router via `.route("/items/{id}", get(get_item))` (Axum 0.8+; Axum 0.7 uses `/:id`).
  4. Map domain errors in a single `AppError` enum implementing `IntoResponse` (never leak raw `sqlx::Error` or stack traces to clients).
- **State & middleware:** Pass shared pools/clients via `State<AppState>` where `AppState: Clone` (wrap non-cheap fields in `Arc`; use `axum::extract::FromRef` to expose narrow sub-states to handlers). Apply Tower layers (`TraceLayer`, `tower_http::timeout::TimeoutLayer`, `CorsLayer`) from inner to outer knowing that **the last `.layer()` added runs first on incoming requests**.
- **Shutdown & body limits:** Attach `.with_graceful_shutdown(...)` to `axum::serve` for SIGTERM/SIGINT draining, and configure `DefaultBodyLimit` explicitly on upload/JSON routes.
- **Testing:** Call `app.oneshot(Request::builder()...)` via `tower::ServiceExt` without binding a TCP socket. Keep pure domain tests DB-free; run SQLx tests with `#[sqlx::test]` against a disposable database when testing real queries.

### Real pitfalls & anti-patterns
- **Axum 0.8 breaking syntax:** `/:id` and `/*rest` panic at startup in Axum 0.8+ unless updated to `/{id}` and `/{*rest}`; `FromRequest` / `FromRequestParts` no longer need `#[async_trait]`.
- **`tower_http::timeout::TimeoutLayer` vs `tower::timeout::TimeoutLayer`:** Raw `tower::timeout::TimeoutLayer` produces a `BoxError` and **fails to compile** on an Axum `Router` (which requires `Infallible` errors) unless wrapped with `HandleErrorLayer`. Use `tower_http::timeout::TimeoutLayer` instead (in `tower-http` 0.6+, prefer `TimeoutLayer::with_status_code(StatusCode::REQUEST_TIMEOUT, duration)` over deprecated `TimeoutLayer::new`).
- **Extractor ordering:** Body-consuming extractors (`Json<T>`, `Form<T>`, `Bytes`) **must be the last parameter** in a handler signature.
- **SQLx offline builds & multi-replica migrations:** `sqlx::query!` needs a live DB or committed `.sqlx/` cache built with `cargo sqlx prepare` (`SQLX_OFFLINE=true` in CI/Docker); run `sqlx::migrate!` via a single init job or advisory lock rather than racing across multi-replica pod startups. For multi-DB or zero-DB builds, runtime `sqlx::query_as::<_, Row>(...)` paired with integration tests is a clean option.
- **Database TLS is never "documented only":** if the database requires TLS (for example `ssl-mode=REQUIRED` / `sslmode=require`) or a production database is targeted, enable the driver TLS feature in `Cargo.toml`/config (for SQLx, `tls-rustls` or `tls-native-tls`) and verify it builds (`cargo check`, `clippy`, `test`), or keep it as a blocking **High** finding until resolved. Only an explicit user waiver for a local-only toy target allows otherwise.
- **Security traps (see `migration-security-review`):** reject `Host` with userinfo (`attacker@evil.com`, accepted by `http::uri::Authority`) before building `Location`, or use `PUBLIC_BASE_URL`; use redacted `Debug` on config holding secrets; run BCrypt/Argon2 in `spawn_blocking`, never in `OnceLock::get_or_init`.
- **Pool starvation & locks across `.await`:** Never hold a `std::sync::Mutex` guard across an `.await`; set explicit `max_connections` and `acquire_timeout` on `PgPoolOptions` / `MySqlPoolOptions`.

### Clean code & minimal-surface discipline
- Skip generic `Repository<T>` traits unless you genuinely swap storage engines; pass `&PgPool` or `&mut Transaction<'_, Postgres>` directly to focused query functions.
- Keep handlers thin: parse/extract -> call domain/query function -> return `Result<Json<T>, AppError>`.

---

## 2. Loco.rs (Batteries-Included SaaS & CRUD Backends)

*Target fit:* Convention-driven SaaS/CRUD backends migrating from Laravel, Rails, Django, or fullstack FastAPI. *(Framework selection lives in Layer 01 `framework_selector.md`.)*

### Day-2 maintenance & adding a new feature
- **Core invariant:** Everything hangs off `AppContext` (`ctx.db`, `ctx.mailer`, `ctx.config`, `ctx.storage`, `ctx.queue_provider`). Keep `src/app.rs` clean and follow Loco's directory conventions: `src/controllers/`, `src/models/`, `src/views/`, `src/workers/`, `src/mailers/`, `src/tasks/`, `migration/`.
- **Adding a feature:**
  1. Prefer `cargo loco generate model|controller|worker|mailer|scaffold` so migrations, entity wiring, and route registration match the installed Loco version.
  2. Put DB writes and domain rules on model methods or focused domain modules; keep controllers limited to HTTP binding and `format::json(...)`.
  3. Register new routes in `src/app.rs` (`AppRoutes::with_default_routes().add_route(...)`) and workers in `connect_workers`.
- **Testing:** Use `loco_rs::testing::prelude::*` (`request::<App, _, _>` with `serial_test::serial`) to boot the test `AppContext`, run migrations, and hit controllers end-to-end.

### Real pitfalls & anti-patterns
- **Guessing Loco/SeaORM APIs:** Loco evolves quickly across minor releases; inspect the actual `loco-rs` version in `Cargo.toml` and `cargo loco --help` (note standalone `loco` CLI vs `cargo loco` alias) instead of guessing signatures.
- **`workers.mode` prod/test mismatch:** Explicitly configure `workers.mode` (`BackgroundQueue`, `ForegroundBlocking`, or `BackgroundAsync`) per environment profile — leaving `ForegroundBlocking` in production blocks HTTP handlers, while assuming queue retries exist in `BackgroundAsync` drops jobs on restart.
- **Fat controllers & bypassing `AppContext`:** Constructing ad-hoc DB pools or SMTP clients outside `AppContext` breaks test isolation and configuration profiles (`config/development.yaml`, `config/test.yaml`, `config/production.yaml`).
- **Skipping migrations:** Always evolve schema via SeaORM migrations in `migration/` rather than manual `ALTER TABLE` statements.

### Clean code & minimal-surface discipline
- Delete unused generated stubs (empty views/workers/mailers) immediately after scaffolding.
- Do not wrap SeaORM models in redundant DTO/service layers when the controller can call a concise model method directly.

---

## 3. Actix Web (Worker-Per-Core High-Throughput APIs)

*Target fit:* Maximum-throughput HTTP services or teams already standardized on Actix Web. *(Framework selection lives in Layer 01 `framework_selector.md`.)*

### Day-2 maintenance & adding a new feature
- **Layout:** Group routes with `pub fn configure(cfg: &mut web::ServiceConfig)` per domain module so `main.rs` and tests share identical wiring.
- **Adding an endpoint:** Define handler with typed extractors (`web::Path`, `web::Query`, `web::Json`, `web::Data<AppState>`), register inside `configure`, and implement `actix_web::ResponseError` on a single domain error enum.
- **Testing:** Use `actix_web::test::init_service(App::new().app_data(...).configure(...))` and `test::call_service` / `test::read_body_json`.

### Real pitfalls & anti-patterns
- **Creating `PgPool` / `web::Data` inside `HttpServer::new(move || ...)`:** The closure runs **once per OS worker thread** — construct pools and shared `web::Data::new(...)` *outside* `HttpServer::new` and `.clone()` into each worker, or you will silently multiply DB connection pools by CPU count.
- **Missing `web::Data` registration:** Extracting `web::Data<T>` without registering the exact type `T` in `.app_data(data.clone())` fails at runtime with HTTP 500 rather than at compile time.
- **Double-wrapping `Arc`:** `web::Data::new(x)` already wraps `x` in an `Arc`; avoid `web::Data<Arc<T>>`.
- **Blocking the worker thread:** Never run CPU-heavy or blocking I/O inside an async handler; offload with `web::block`.

### Clean code & minimal-surface discipline
- Prefer `.configure(feature::configure)` over giant `HttpServer::new` closures.
- Keep one `ResponseError` enum per bounded context instead of ad-hoc `HttpResponse::InternalServerError()` calls scattered across handlers.

---

## 4. Salvo (Unified Handler & OpenAPI-First APIs)

*Target fit:* Ergonomic, batteries-included Rust APIs needing built-in OpenAPI, JWT, CORS, and session hoops. *(Framework selection lives in Layer 01 `framework_selector.md`.)*

### Day-2 maintenance & adding a new feature
- **Core model:** Everything (handlers and middleware) is a `Handler`, shared per-request state flows through `Depot`, and middleware chains use `FlowCtrl`.
- **Adding an endpoint:** Annotate with `#[handler]` (or `#[endpoint]` for automatic OpenAPI schema generation), attach to a domain `Router::with_path(...)`, and attach middleware with `.hoop(...)`.
- **Testing:** Use `salvo::test::TestClient` against your `Service::new(router)` without opening a network port.

### Real pitfalls & anti-patterns
- **`Depot` API mismatch & `oapi` feature:** `depot.inject(val)` / `depot.obtain::<T>()` are **type-keyed** (missing type errors at runtime), whereas `depot.insert("k", val)` / `depot.get::<T>("k")` are **string-keyed** — never mix them for the same value. Enable Salvo's `oapi` feature flag before using `#[endpoint]`.
- **Forgetting `ctrl.skip_rest()`:** In auth/rate-limit hoops, always call `ctrl.skip_rest()` after writing an error response so downstream handlers do not execute.

### Clean code & minimal-surface discipline
- Keep hoops focused on cross-cutting concerns (auth, tracing, rate limits); never hide business logic in `Depot` mutations.

---

## 5. SeaORM (Async Entity & Migration Layer)

*Target fit:* Dynamic query building, multi-DB targets, and typed entity relations (default with Loco.rs). *(Framework selection lives in Layer 01 `framework_selector.md`.)*

### Day-2 maintenance & adding a new feature
- **Check version (1.x vs 2.x):** Verify `sea-orm` version in `Cargo.toml` before generating entities or writing relations (SeaORM 2.x changes entity macros and relation ergonomics).
- **Workflow:** Author forward + backward migrations in `migration/` -> run migrations -> regenerate or update entities -> write queries inside transactions (`db.transaction(|txn| ...)`) for multi-row writes.

### Real pitfalls & anti-patterns
- **N+1 lazy queries:** Never loop over parent models calling `find_related`; use `find_with_related` or `load_many` batching.
- **Transaction closure & error typing:** `db.transaction(|txn| Box::pin(async move { ... }))` requires a pinned boxed future; map `TransactionError<E>` explicitly to distinguish connection/commit failures (`TransactionError::Connection`) from domain rollbacks (`TransactionError::Transaction(e)`).
- **Silent partial updates:** Distinguish `ActiveValue::NotSet` vs `ActiveValue::Set(None)` on nullable columns when patching records.

### Clean code & minimal-surface discipline
- Use `QuerySelect::columns` + `into_model::<PartialRow>()` for read-heavy projections instead of loading full wide entities.

---

## 6. Tonic (gRPC Microservices)

*Target fit:* Strongly typed internal service-to-service RPC, bidirectional streaming, or Java/Go gRPC ports. *(Framework selection lives in Layer 01 `framework_selector.md`.)*

### Day-2 maintenance & adding a new feature
- **Proto-first workflow:** Check the pinned `tonic` version first — **Tonic 0.14+ split protobuf support into `tonic-prost` and `tonic-prost-build`** (Tonic `<= 0.13` uses `tonic-build` directly). Edit `.proto` files -> regenerate in `build.rs` -> implement the generated service trait -> map domain errors cleanly to `tonic::Status` codes (`InvalidArgument`, `NotFound`, `FailedPrecondition`).
- **Testing:** Instantiate the service struct directly for unit tests, or spin up an ephemeral `TcpListener::bind("127.0.0.1:0")` for full wire/interceptor tests.

### Real pitfalls & anti-patterns
- **Breaking proto wire compatibility:** Never reuse or renumber existing protobuf field tags; mark removed fields `reserved`.
- **Kubernetes L4 connection pinning:** Standard ClusterIP services balance TCP connections, not HTTP/2 RPCs — long-lived gRPC channels pin traffic to one pod. Use headless DNS + client-side load balancing, a service mesh, or an L7 proxy.
- **Missing keepalive & message caps:** Configure `http2_keepalive_interval` / `http2_keepalive_timeout` to detect dead peers, enforce server-side timeouts via `tower_http::timeout` / Tonic `.timeout(...)`, and cap inbound message sizes via `max_decoding_message_size`.

### Clean code & minimal-surface discipline
- Keep generated protobuf structs at the transport boundary; convert into small domain types at the handler edge so domain logic stays decoupled from wire evolution.
