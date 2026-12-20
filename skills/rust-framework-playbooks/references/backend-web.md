# Backend, API, Data & RPC Playbooks (Rust)

Curated implementation and day-2 maintenance guides. Check `Cargo.toml` versions before applying version-specific syntax.

---

## 1. Axum + SQLx (Thin, Explicit Web APIs)

### When to pick vs alternatives
- **Pick Axum + SQLx** for microservices, REST/JSON APIs, webhooks, BFFs, and high-throughput backends migrating from Express, FastAPI, Gin, or Spring Boot REST where you want explicit SQL, standard Tokio/Tower middleware, and zero framework magic.
- **Counter-proposal:** Pick **Loco.rs** if the roadmap needs rapid CRUD scaffolding, built-in auth, mailers, and background jobs out of the box.

### Day-2 maintenance & adding a new feature
- **Layout:** Keep flat feature modules (`src/routes/<feature>.rs`, `src/domain/<feature>.rs`, `src/db/`, `src/error.rs`, `src/state.rs`). Expose `pub fn router(state: AppState) -> Router` from `lib.rs` so integration tests and `main.rs` share the exact app.
- **Adding an endpoint:**
  1. Add a SQL migration under `migrations/` (`sqlx migrate add <name>`).
  2. Add the handler + request/response DTOs in `src/routes/<feature>.rs`.
  3. Mount it on the feature's sub-router via `.route("/items/{id}", get(get_item))` (Axum 0.8+; Axum 0.7 uses `/:id`).
  4. Map domain errors in a single `AppError` enum implementing `IntoResponse` (never leak raw `sqlx::Error` or stack traces to clients).
- **State & middleware:** Pass shared pools/clients via `State<AppState>` where `AppState: Clone` (wrap non-cheap fields in `Arc`). Apply Tower layers (`TraceLayer`, `TimeoutLayer`, `CorsLayer`) from inner to outer knowing that **the last `.layer()` added runs first on incoming requests**.
- **Testing:** Call `app.oneshot(Request::builder()...)` via `tower::ServiceExt` without binding a TCP socket. Keep pure domain tests DB-free; run SQLx tests with `#[sqlx::test]` against a disposable database when testing real queries.

### Real pitfalls & anti-patterns
- **Axum 0.8 breaking syntax:** `/:id` and `/*rest` panic at startup in Axum 0.8+ unless updated to `/{id}` and `/{*rest}`; `FromRequest` / `FromRequestParts` no longer need `#[async_trait]`.
- **Extractor ordering:** Body-consuming extractors (`Json<T>`, `Form<T>`, `Bytes`) **must be the last parameter** in a handler signature.
- **SQLx compile-time vs runtime:** `sqlx::query!` requires a live DB or up-to-date `.sqlx/` offline cache in CI; use runtime `sqlx::query_as::<_, Row>(...)` when multi-DB or zero-DB CI builds are prioritized, and lock SQL correctness with integration tests.
- **Pool starvation & locks across `.await`:** Never hold a `std::sync::Mutex` guard across an `.await`; set explicit `max_connections` and `acquire_timeout` on `PgPoolOptions` / `MySqlPoolOptions`.

### Clean code & minimal-surface discipline
- Skip generic `Repository<T>` traits unless you genuinely swap storage engines; pass `&PgPool` or `&mut Transaction<'_, Postgres>` directly to focused query functions.
- Keep handlers thin: parse/extract -> call domain/query function -> return `Result<Json<T>, AppError>`.

---

## 2. Loco.rs (Batteries-Included SaaS & CRUD Backends)

### When to pick vs alternatives
- **Pick Loco.rs** when migrating from **Laravel, Rails, Django, or CRUD-heavy FastAPI** and the roadmap needs auth, SeaORM models/migrations, background workers (Sidekiq-style), mailers, scheduled tasks, and rapid feature velocity.
- **Counter-proposal:** Pick **Axum + SQLx** if you want raw SQL control, minimal dependencies, or a tiny single-purpose service.

### Day-2 maintenance & adding a new feature
- **Core invariant:** Everything hangs off `AppContext` (`ctx.db`, `ctx.mailer`, `ctx.config`, `ctx.storage`, `ctx.queue_provider`). Keep `src/app.rs` clean and follow Loco's directory conventions: `src/controllers/`, `src/models/`, `src/views/`, `src/workers/`, `src/mailers/`, `src/tasks/`, `migration/`.
- **Adding a feature:**
  1. Prefer `cargo loco generate model|controller|worker|mailer|scaffold` so migrations, entity wiring, and route registration match the installed Loco version.
  2. Put DB writes and domain rules on model methods or focused domain modules; keep controllers limited to HTTP binding and `format::json(...)`.
  3. Register new routes in `src/app.rs` (`AppRoutes::with_default_routes().add_route(...)`) and workers in `connect_workers`.
- **Testing:** Use `loco_rs::testing::prelude::*` (`request::<App, _, _>` with `serial_test::serial`) to boot the test `AppContext`, run migrations, and hit controllers end-to-end.

### Real pitfalls & anti-patterns
- **Guessing Loco/SeaORM APIs:** Loco evolves quickly across minor releases; inspect the actual `loco-rs` version in `Cargo.toml` and `cargo loco --help` instead of guessing signatures.
- **Fat controllers & bypassing `AppContext`:** Constructing ad-hoc DB pools or SMTP clients outside `AppContext` breaks test isolation and configuration profiles (`config/development.yaml`, `config/test.yaml`, `config/production.yaml`).
- **Skipping migrations:** Always evolve schema via SeaORM migrations in `migration/` rather than manual `ALTER TABLE` statements.

### Clean code & minimal-surface discipline
- Delete unused generated stubs (empty views/workers/mailers) immediately after scaffolding.
- Do not wrap SeaORM models in redundant DTO/service layers when the controller can call a concise model method directly.

---

## 3. Actix Web (Worker-Per-Core High-Throughput APIs)

### When to pick vs alternatives
- **Pick Actix Web** when maximum raw HTTP throughput matters, the team already knows Actix, or an existing Actix codebase is being extended.
- **Counter-proposal:** Pick **Axum** for new greenfield services when Tower/Tonic ecosystem sharing is more valuable than marginal microbenchmark gains.

### Day-2 maintenance & adding a new feature
- **Layout:** Group routes with `pub fn configure(cfg: &mut web::ServiceConfig)` per domain module so `main.rs` and tests share identical wiring.
- **Adding an endpoint:** Define handler with typed extractors (`web::Path`, `web::Query`, `web::Json`, `web::Data<AppState>`), register inside `configure`, and implement `actix_web::ResponseError` on a single domain error enum.
- **Testing:** Use `actix_web::test::init_service(App::new().app_data(...).configure(...))` and `test::call_service` / `test::read_body_json`.

### Real pitfalls & anti-patterns
- **Missing `web::Data` registration:** Extracting `web::Data<T>` without registering the exact type `T` in `.app_data(data.clone())` fails at runtime with HTTP 500 rather than at compile time.
- **Double-wrapping `Arc`:** `web::Data::new(x)` already wraps `x` in an `Arc`; avoid `web::Data<Arc<T>>`.
- **Blocking the worker thread:** Never run CPU-heavy or blocking I/O inside an async handler; offload with `web::block`.

### Clean code & minimal-surface discipline
- Prefer `.configure(feature::configure)` over giant `HttpServer::new` closures.
- Keep one `ResponseError` enum per bounded context instead of ad-hoc `HttpResponse::InternalServerError()` calls scattered across handlers.

---

## 4. Salvo (Unified Handler & OpenAPI-First APIs)

### When to pick vs alternatives
- **Pick Salvo** when you want an ergonomic, batteries-included Rust web framework with built-in OpenAPI (`#[endpoint]`), JWT, CORS, and session hoops without wiring a dozen separate crates.
- **Counter-proposal:** Pick **Axum** if you rely heavily on standard Tower middleware or Tonic gRPC integration.

### Day-2 maintenance & adding a new feature
- **Core model:** Everything (handlers and middleware) is a `Handler`, shared per-request state flows through `Depot`, and middleware chains use `FlowCtrl`.
- **Adding an endpoint:** Annotate with `#[handler]` (or `#[endpoint]` for automatic OpenAPI schema generation), attach to a domain `Router::with_path(...)`, and attach middleware with `.hoop(...)`.
- **Testing:** Use `salvo::test::TestClient` against your `Service::new(router)` without opening a network port.

### Real pitfalls & anti-patterns
- **Untyped `Depot` keys:** Reading the wrong type from `depot.obtain::<T>()` fails at runtime; wrap typed accessors in small helper methods on a request context type if used in more than two places.
- **Forgetting `ctrl.skip_rest()`:** In auth/rate-limit hoops, always call `ctrl.skip_rest()` after writing an error response so downstream handlers do not execute.

### Clean code & minimal-surface discipline
- Keep hoops focused on cross-cutting concerns (auth, tracing, rate limits); never hide business logic in `Depot` mutations.

---

## 5. SeaORM (Async Entity & Migration Layer)

### When to pick vs alternatives
- **Pick SeaORM** with **Loco.rs** or when dynamic query building, multi-database support (Postgres/MySQL/SQLite), and typed entity relations outweigh raw SQL ergonomics.
- **Counter-proposal:** Pick **SQLx** when queries are complex SQL/analytics or you want zero ORM abstraction overhead.

### Day-2 maintenance & adding a new feature
- **Check version (1.x vs 2.x):** Verify `sea-orm` version in `Cargo.toml` before generating entities or writing relations (SeaORM 2.x changes entity macros and relation ergonomics).
- **Workflow:** Author forward + backward migrations in `migration/` -> run migrations -> regenerate or update entities -> write queries inside transactions (`db.transaction(|txn| ...)`) for multi-row writes.

### Real pitfalls & anti-patterns
- **N+1 lazy queries:** Never loop over parent models calling `find_related`; use `find_with_related` or `load_many` batching.
- **Silent partial updates:** Distinguish `ActiveValue::NotSet` vs `ActiveValue::Set(None)` on nullable columns when patching records.

### Clean code & minimal-surface discipline
- Use `QuerySelect::columns` + `into_model::<PartialRow>()` for read-heavy projections instead of loading full wide entities.

---

## 6. Tonic (gRPC Microservices)

### When to pick vs alternatives
- **Pick Tonic** for strongly typed internal service-to-service RPC, bidirectional streaming, or migrating Java/Go gRPC services.
- **Counter-proposal:** Pick **Axum JSON/HTTP** for public/browser APIs unless gRPC-Web or Connect is explicitly required.

### Day-2 maintenance & adding a new feature
- **Proto-first workflow:** Edit `.proto` files -> regenerate via `tonic-build` in `build.rs` -> implement the generated service trait -> map domain errors cleanly to `tonic::Status` codes (`InvalidArgument`, `NotFound`, `FailedPrecondition`).
- **Testing:** Instantiate the service struct directly for unit tests, or spin up an ephemeral `TcpListener::bind("127.0.0.1:0")` for full wire/interceptor tests.

### Real pitfalls & anti-patterns
- **Breaking proto wire compatibility:** Never reuse or renumber existing protobuf field tags; mark removed fields `reserved`.
- **Unbounded streams / missing deadlines:** Always enforce server-side timeouts via Tower `TimeoutLayer` and cap inbound message sizes.

### Clean code & minimal-surface discipline
- Keep generated protobuf structs at the transport boundary; convert into small domain types at the handler edge so domain logic stays decoupled from wire evolution.
