# CodeIgniter 4 -> Rust

Use this reference **only** when Step 0 detected CI4 (`app/Config/App.php`, `spark`, or `composer.json` requiring `codeigniter4/framework`). Do not apply CI3 names such as `MY_Controller`, hooks, `$this->load->view()` or `$this->input` here.

## 1. CI4 layout inventory

| CI4 location | What to inventory |
| --- | --- |
| `app/Config/Routes.php` | Route groups, resources, filters per route, auto-routing setting (`setAutoRoute`), 404 override |
| `app/Config/Filters.php` | Aliases, `$globals` before/after filters, per-URI filters, required filters |
| `app/Config/Services.php` | Shared services and overrides of core services |
| `app/Config/Events.php` | Event listeners (`pre_system`, `post_controller_constructor`, custom events) |
| `app/Config/Auth*.php`, Shield config | Authenticators, permissions, groups |
| `app/Controllers/`, `app/Models/`, `app/Entities/` | Controllers (including `ResourceController`), models, entities |
| `app/Commands/` | Spark commands |
| `app/Views/`, view cells, layouts | Server-rendered UI |
| `app/Database/Migrations/`, `app/Database/Seeds/` | Schema history and seed data |
| `.env` | Environment, `app.baseURL`, DB, session driver, cache handler (read keys only; never copy secrets into docs) |

Auto-routing may be enabled in older CI4 apps: URLs can reach controller methods without a declared route. Enumerate public controller methods for the parity judge.

## 2. `BaseController` and `ResourceController` -> Axum typed extractors and responses

- `BaseController::initController()` commonly loads helpers (`$this->helpers`) and sets up request-wide state. Move each responsibility to middleware or extractors.
- `ResourceController` / `ResourcePresenter` provide REST actions (`index`, `show`, `new`, `create`, `edit`, `update`, `delete`) and respond via `respond()`, `failValidationErrors()`, `failNotFound()`, which perform **content negotiation** (JSON vs XML) based on `Accept` and format settings.
- In Rust, use typed extractors (`Path`, `Query`, `Json<T>`, `Form<T>`) and typed response wrappers implementing `IntoResponse`. If clients rely on XML responses or specific error envelopes (`{"status": 400, "error": 400, "messages": {...}}`), reproduce them exactly.
- `$this->request->getJSON(true)`, `getPost()`, `getVar()` differ in source precedence; record which one each endpoint uses.

## 3. Models, Entities and callbacks -> explicit domain/repository layer

- CI4 `Model` combines query builder, validation (`$validationRules`), mass-assignment protection (`$allowedFields`), timestamps (`$useTimestamps`, `$createdField`, `$updatedField`), soft deletes (`$useSoftDeletes`, `deleted_at`), and callbacks.
- Fields not in `$allowedFields` are silently dropped on insert/update. Reproduce that filtering explicitly when accepting request bodies, or document the intentional change.
- Callbacks (`beforeInsert`, `afterInsert`, `beforeUpdate`, `afterFind`, `beforeDelete`, ...) often hash passwords, cast JSON columns, or transform results. They run implicitly; in Rust call them explicitly in the repository/service so behavior is visible and testable.
- `afterFind` transformations (for example decoding JSON or formatting dates) affect every read path; missing them breaks parity.
- Soft deletes: `findAll()` excludes rows with `deleted_at` set unless `withDeleted()` is used; `delete()` with `$useSoftDeletes` sets `deleted_at`, and `purgeDeleted()` removes them. In Rust add explicit `WHERE deleted_at IS NULL` scopes (or views) and test both paths.
- Entities (`CodeIgniter\Entity\Entity`) provide getters/setters, casts (`$casts`, `$dates`) and mutators. Map to Rust structs with custom `Serialize`/`Deserialize` or `sqlx::Type` implementations.
- Model validation runs on save by default (`$skipValidation`); decide where validation lives in Rust (DTO vs service) and keep error parity.

## 4. Route groups and Filters -> Tower middleware

- Filters implement `FilterInterface` with `before()` and `after()`; `before()` may return a `ResponseInterface` or redirect to stop the request.
- `$globals['before']` commonly includes `csrf`, `invalidchars`, `secureheaders`; `after` may include `secureheaders` or `toolbar` in debug.
- Map each filter alias to a Tower layer, and preserve order: global before -> route before -> handler -> route after -> global after.
- Route groups (`$routes->group('api', ['filter' => 'apiauth', 'namespace' => ...], ...)`) become nested Axum routers with `route_layer`.

## 5. Services (`Config\Services`) -> `AppState` / trait-based DI

- `Services::renderer()`, `service('cache')`, and custom services act as a service locator with shared instances (`$getShared = true`).
- In Rust, construct dependencies once at startup and store them in `AppState`; use traits (`Arc<dyn Mailer>`) when tests need fakes.
- Overridden core services (for example a custom renderer or session handler) change framework behavior; find overrides in `app/Config/Services.php` before assuming defaults.

## 6. Authentication: CodeIgniter Shield -> `axum-login` / JWT / session middleware

- Shield provides session and token authenticators, magic links, access tokens (hashed in `auth_identities`), groups, permissions and matrix configuration.
- Inventory: which authenticator each route group uses, token storage and hashing, remember-me cookies, login throttling, and permission checks (`$user->can('...')`, `inGroup()`).
- Rust options: `axum-login` + session store for cookie sessions; JWT (`jsonwebtoken`) for stateless APIs; custom middleware validating Shield access tokens against the same table during coexistence.
- Password hashes: Shield uses PHP `password_hash()` (bcrypt or Argon2 depending on version/config). Verify with a compatible crate (`bcrypt`, `argon2`) and rehash on login if parameters change.
- Keep 401/403 bodies and redirects identical for API and web clients.

## 7. Migrations and seeders -> forward-only `sqlx migrate`

- CI4 migrations (`up()`/`down()`) tracked in the `migrations` table become forward-only SQL files in `migrations/` applied by `sqlx migrate run`.
- Keep **one schema owner** during coexistence: either CI4 keeps running migrations until cutover, or Rust takes over after a recorded baseline. Never let both apply schema changes.
- Seeders become idempotent SQL or Rust fixtures for tests and environments.

## 8. Events, views, Spark commands

- Events (`Events::on('...', ...)`, `Events::trigger()`) become explicit service calls, domain events, or an in-process channel; list listeners and side effects.
- View layouts (`$this->extend()`, `$this->section()`), partials and **View Cells** (reusable fragments with logic) map to Askama/Tera template inheritance and includes, or to frontend components if the UI becomes a JSON API + SPA.
- Spark commands (`app/Commands/`, `php spark app:sync`) become `clap` subcommands in a Rust binary; keep names, arguments, exit codes and output if cron or scripts depend on them. Cron entries calling `spark` must be repointed at cutover.

## 9. Uploads, caching, logging, errors

- `UploadedFile` (`$this->request->getFile('avatar')`, `isValid()`, `hasMoved()`, `move()`, `getRandomName()`) -> Axum `Multipart`; validate size and real content type, generate random server-side names, store outside the web root or in object storage.
- Cache: `cache()->remember()`, `save()`, `get()`, atomic counters (`increment()`/`decrement()`), handlers (file, Redis, Memcached, predis). Map to a Redis client or cache crate; atomic counters used for rate limiting must stay atomic across processes.
- Logging: `log_message()` and logger thresholds -> `tracing` + `tracing-subscriber`, with structured fields and no secrets.
- Errors: CI4 exception pages differ by environment (`CI_ENVIRONMENT`); production returns generic error pages/JSON. Match production output, never leak stack traces.

## 10. Tests: PHPUnit feature/controller tests -> Rust integration parity tests

- CI4 tests use `FeatureTestTrait`, `ControllerTestTrait`, `DatabaseTestTrait` (`$refresh`, `$seed`), `withSession()`, `withHeaders()`.
- Port each feature test with its feature. In Rust, run integration tests against the router (for example `tower::ServiceExt::oneshot` or `axum-test`) with a dedicated test database per test or transaction rollback.
- Add golden comparisons from the public-surface judge: status, headers, cookies, JSON shape, validation errors, redirects.

## 11. CI4 -> Rust mapping summary

| CI4 | Rust target | Trap to check |
| --- | --- | --- |
| `BaseController`, `ResourceController` | Axum handlers, typed extractors/responses | Content negotiation, REST error envelope |
| Models, Entities, callbacks, soft deletes | Domain/repository layer, explicit scopes | `$allowedFields`, `afterFind`, `deleted_at` |
| Route groups, Filters | Nested routers, ordered Tower layers | Before/after order, early responses |
| `Config\Services` | `AppState`, trait DI | Overridden core services, shared instances |
| Shield | `axum-login`, JWT, token middleware | Password hash algorithm, token hashing |
| Migrations, seeders | Forward-only `sqlx migrate` | Single schema owner |
| Events, layouts, cells | Explicit calls, Askama/Tera | Hidden listeners |
| Spark commands | `clap` subcommands | Cron dependencies, exit codes |
| `UploadedFile`, cache, logs | Multipart, Redis/cache, `tracing` | Content-type trust, atomic counters |
| PHPUnit feature tests | Rust integration parity tests | Session/header helpers |
