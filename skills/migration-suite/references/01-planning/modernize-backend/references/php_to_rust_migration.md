# PHP -> Rust Migration Playbook (Plain PHP, PHP-FPM, Symfony, Laravel, CodeIgniter, Legacy)

Use this guide when a PHP system (plain PHP / PHP-FPM, Symfony, Laravel, CodeIgniter 3/4, or legacy procedural code) is a candidate for Rust. It complements [laravel_migration.md](laravel_migration.md), which compares **optimize in place vs strangler-fig vs full rewrite** for Laravel and maps Laravel to both Go and Rust. **Run the counter-proposal first:** for many PHP apps, Octane/FrankenPHP, OPcache, indexes and N+1 fixes remove the bottleneck without a rewrite.

Everything here still runs under the parent skill's gates: baseline, Challenge, four-bucket matrix, blueprint, and **user approval before any code change**.

## 1. Incremental strangler-fig phases (plain PHP / PHP-FPM / Symfony / legacy)

Move risk from low to high. Each phase ends with a check against the parity judge from Phase 0, and by default waits for the user's go-ahead before the next one.

| Phase | Scope | How | Exit check |
| --- | --- | --- | --- |
| **0. Baseline & judge** | Freeze the public contract | Build a golden suite that drives the **live PHP-FPM app only through its public surface** (HTTP requests, CLI argv/stdout/exit codes, files, queue payloads). Record status, headers, body shape, redirects, cookies, DB side effects. Validate the judge on the original and on deliberately broken variants. | Judge passes on PHP and fails on broken code. Baseline RSS / RPS / p95 / p99 recorded. |
| **1. Pure compute / validation / CPU hot paths** | Stateless logic: validators, parsers, pricing, image/PDF work | Call Rust from PHP through **PHP FFI** (`FFI::cdef` on a `cdylib`, ownership of returned strings defined explicitly), or run an isolated **Rust worker/sidecar** over HTTP/gRPC/Unix socket. Keep the PHP API unchanged. | Same outputs as PHP on the golden inputs; measured speedup; FFI boundary covered by the definition-of-done `unsafe` exception rules. |
| **2. Background jobs / queue consumers / cron** | Workers already decoupled by a queue | Point a Rust consumer at the same Redis / database / AMQP / SQS queue. Keep payload formats backward compatible; run PHP and Rust consumers side by side on separate queues or with a routing key before switching. | Job payloads, retries, idempotency and resulting DB state match; no duplicate side effects. |
| **3. Read-only `GET` endpoints** | Safe, cacheable reads | Route selected paths to the Rust service in Caddy/Nginx/Cloudflare. **Shadow** read traffic to Rust and diff responses without serving them. | Shadow diffs at zero (or explained) for status, headers, body, pagination; p95/p99 not worse. |
| **4. Write / mutation endpoints** (`POST`/`PUT`/`PATCH`/`DELETE`) | State changes | Share the DB schema with **one schema owner** and expand-contract migrations. Match transaction boundaries, idempotency keys, validation errors, and emitted events/jobs. Canary a small share of writes. | Transactional and idempotency parity (replays, double submits, partial failures); rollback rehearsed at the proxy. |
| **5. Full cutover** | Remaining PHP routes, views, admin, cron | Shift the last routes, move scheduled tasks, then retire PHP-FPM only with the user's approval and after a soak period. | Go/No-Go = proceed; PHP-FPM decommission plan and rollback artifact kept. |

## 2. PHP -> Rust paradigm traps (map each in the four-bucket plan)

| Trap | PHP behavior | Rust consequence | Bucket & action |
| --- | --- | --- | --- |
| **Request lifecycle** | Shared-nothing: globals, `$_SESSION`, static variables and in-memory caches are discarded after every PHP-FPM request. | One long-lived Tokio process serves many concurrent requests. State kept in `static`/`Arc<Mutex<_>>` survives across requests and users; leaks and stale caches accumulate; a connection pool replaces per-request connects. | **2.** Put shared state in explicit `AppState`; scope DB transactions per request/use case; set pool sizes and timeouts; add memory and connection metrics. Audit anything that relied on "reset every request". |
| **Loose typing / type juggling** | `"0"`, `0`, `null`, `""`, `false` compare loosely; form and query values arrive as strings; `"true"`/`"on"` booleans. | `serde` rejects type mismatches by default and returns 4xx where PHP silently coerced. | **2.** Typed request structs; accept legacy encodings with custom deserializers or `serde_with` only where old clients need it; keep the old error shape. |
| **Empty array vs object** | An empty PHP array encodes as `[]`, an associative one as `{}`; the same field can switch shape depending on data. | `Vec<T>` always serializes as `[]`, `HashMap` as `{}`; clients that branch on shape break. | **2.** Decide the shape per field from recorded responses; use a typed DTO; add a golden-suite case for the empty case. |
| **Associative arrays** | One `array` type is list, ordered map, set and ad-hoc record. | Split into `Vec<T>`, `HashMap<K, V>` / `IndexMap<K, V>` (when key order is observable), or a typed struct/enum. | **2.** Do not port arrays as `serde_json::Value` everywhere; type each shape. |
| **Errors** | `@` suppression hides notices; warnings may print into output; exceptions bubble to a handler. | `Result<T, E>` / `Option<T>`; panics abort the task and can leak internals. | **2.** Map each PHP warning/exception path to a structured error type and the exact HTTP status/body contract; no `unwrap()` on request data. |
| **Dates & timezones** | Carbon / `DateTimeImmutable`; default timezone from `date_default_timezone_set` or `php.ini`; mutable dates. | `chrono` or `jiff` with explicit zones; store UTC, convert on output. | **2.** Record the app timezone and output formats (including Carbon format strings and offsets) in the contract; test DST edges. |
| **Sessions, auth, CSRF, uploads** | Session files or Redis/`ci_sessions`; cookie names and serialization format; CSRF tokens; `multipart/form-data` limits; password hashes (`password_hash`, bcrypt, sometimes legacy MD5/SHA1). | Rust must read the same sessions/tokens during coexistence. | **2/3.** Choose shared Redis sessions, JWT, or a session-introspection bridge at the proxy; verify password hashes with compatible crates (`bcrypt`, `argon2`) and plan rehash-on-login for legacy hashes; match upload size limits and stored paths. Security gate: [security_review.md](security_review.md). |
| **Dynamic dispatch & magic** | `__call`, `__get`, variable functions, runtime includes. | Resolved at compile time. | **2/3.** Replace with enums + `match`, traits, or explicit registries; list plugin-like features as gaps. |
| **Composer packages** | Framework-specific packages (PDF, payments, admin). | May have no Rust equivalent. | **3.** For each, propose: keep in PHP strangler, external service, or rewrite; user approves. |

## 3. Laravel PHP -> Rust: target mapping and high-value gotchas

Targets: **`Axum + SQLx`** (explicit, compile-time checked SQL), **`Loco.rs`** (Rails/Laravel-like MVC, SeaORM, workers, mailers), or **`laravel-rust`** (Laravel for Rust). `laravel-rust` is in beta and pre-1.0 releases may change APIs; before locking it in, check the crate version and its **bundled docs** for every API you plan to use. Otherwise default to `Loco.rs` or `Axum + SQLx`, and keep **optimize in place** (Octane/FrankenPHP + PHPStan/Rector) as a real counter-proposal.

| Laravel PHP | Rust (Axum / Loco / laravel-rust) | Gotcha to lock with tests |
| --- | --- | --- |
| Routes, route names, `Route::resource` | Axum `Router` with explicit paths; Loco routes; laravel-rust resource macros linking by handler | Route-model binding 404 behavior, trailing slashes, method spoofing (`_method`). |
| Middleware, kernel groups | Tower layers / Axum middleware; Loco middleware | Order matters; global layers may not see the authenticated user. |
| Form Requests (`rules()`, `authorize()`) | Typed extractors + `validator` / `garde`; laravel-rust input structs | `nullable` -> `Option<T>`; `sometimes` (absent vs null) needs a distinct type; keep the 422 `{ message, errors }` shape if clients depend on it; authorization must be explicit. |
| Eloquent `$fillable` / `$guarded`, `create()` | Explicit insert/update structs or queries; fill structs | Mass-assignment protection disappears unless the input struct lists allowed fields. PATCH: distinguish "absent" from "set to null". |
| Eloquent lazy loading and relations | Explicit joins / preloads (`with`-style in SeaORM), SQLx queries | Hidden N+1 becomes visible; decide loading per endpoint. `delete` on a relation may delete rows where PHP `detach` only unlinks. |
| `SoftDeletes`, `withTrashed` | `deleted_at` column + explicit filter/scope in every query | Forgetting the filter leaks deleted rows; unique indexes must account for soft-deleted rows. |
| Global scopes | Named scopes applied explicitly | Implicit tenant/visibility filters silently vanish. |
| Model observers, events | Domain event handlers / listeners called explicitly from services | Side effects (cache busting, audit logs) hidden in observers; a failing listener may stop later ones. |
| Accessors, mutators, `$hidden`, `$appends`, casts | Methods on the model + response DTOs; `#[serde(skip)]` | Output shape changes if serialization uses the DB struct directly. |
| Migrations `up()` / `down()` | `sqlx migrate`, `sea-orm-migration`; laravel-rust migrations are forward-only | Plan rollback as a new forward migration; one schema owner during strangler-fig. |
| Factories, seeders | Test fixtures / factories in Rust tests; seed functions | Keep deterministic seeds for parity runs. |
| Queues (`ShouldQueue`, `ShouldBeUnique`), Horizon | Loco workers, `apalis`, or Postgres/Redis-backed queues; unique jobs via locks | Serialized job payloads differ between PHP and Rust: do not share a queue across stacks unless payloads are language-neutral JSON. Renaming jobs orphans queued ones. |
| Scheduler (`schedule:run`) | `tokio-cron-scheduler`, systemd timers, K8s CronJob | Schedules may run in UTC instead of the app timezone; replace `withoutOverlapping()` / `onOneServer()` with a distributed lock. |
| Mail, notifications | SMTP/API mail crates, Loco mailers | Check transports (some targets ship no SMTP mailer by default); compare rendered bodies. |
| Blade / Inertia | JSON API + SPA, or Askama/Tera/MiniJinja templates | CSRF failure status differs across stacks (e.g. 419 vs 403); Inertia prop semantics (`lazy`/`optional`) must match the client. |
| Sanctum / Passport, sessions | Token guard over hashed tokens, JWT, or shared session store | Cookie names, token hashing, abilities and CSRF rules must match during coexistence. |
| Facades, `config()`, `env()`, service container | Explicit `AppState` / dependency injection; typed config read at startup | No runtime `env()` reads; in-memory caches are per process, not shared. |
| Carbon, app timezone | `chrono` / `jiff`, UTC storage | Format strings and timezone conversion on display. |
| Pest / PHPUnit feature tests | `cargo test` integration tests against the HTTP surface (e.g. `axum-test`), DB per test | Port each feature's PHP tests with the feature; translate acting-as/fakes into explicit fixtures. |

## 4. CodeIgniter (CI3 & CI4) -> Rust

CodeIgniter apps are usually thinner than Laravel, but CI3 code often mixes controllers, raw SQL and views, so inventory first: routes (`application/config/routes.php` or `app/Config/Routes.php`), controllers, models, hooks/filters, libraries, helpers, session driver, and views.

| CodeIgniter | Rust target | Notes |
| --- | --- | --- |
| `CI_Controller` / `MY_Controller` base classes, constructor auth checks | Axum handlers + Tower middleware / Loco middleware | Move base-controller auth, locale and logging into layers; keep the same redirect/401 behavior. |
| CI3 hooks (`pre_system`, `post_controller_constructor`, ...) and CI4 filters | Tower layers / Axum middleware, ordered explicitly | Hooks run globally; list every hook and its side effects before porting. |
| `get_instance()` super-object, `$this->load->library()`, autoloaded helpers/libraries | Explicit dependency injection through `AppState` (pools, config, clients) | Replace implicit global access with typed fields passed to handlers/services. |
| `$this->db` Query Builder, raw SQL, `$this->db->trans_start()` | `sqlx` (checked queries) or `sea-orm`; `pool.begin()` / explicit transactions | CI3 transactions can be implicit and nested by flags; map each to an explicit commit/rollback scope. Keep one schema owner. |
| CI3 models / CI4 Entities & Models | Repository/service modules + typed structs | Validation rules in CI models become `validator` / `garde` on request DTOs. |
| CI3 sessions (files, database `ci_sessions`, Redis) and CSRF cookies; CI4 session handlers | Shared Redis sessions, JWT, or a proxy session bridge during strangler-fig | Decode the legacy session payload format on the Rust side or move sessions to a shared store before shifting authenticated routes. Match CSRF cookie/token names and failure responses. |
| HMVC modules (third-party modular extensions) | Cargo workspace crates per module | Keep module boundaries; shared code goes to a common crate. |
| PHP views (`application/views`, `app/Views`) | JSON API + separate frontend, or server templates with Askama / Tera | Snapshot rendered HTML for parity if the UI stays server-rendered. |
| CI3 cron via external crontab calling controllers | `tokio-cron-scheduler`, systemd timers, K8s CronJob | Protect CLI-only entry points the same way. |

Counter-proposal for CodeIgniter: upgrade CI3 -> CI4 on a supported PHP version with OPcache, fix queries/indexes, and extract only measured hot paths to Rust via the phases in section 1.

## 5. Parity and cutover guardrails

1. Snapshot response contracts first: JSON shapes (including empty collections), validation error bodies, pagination, date formats, redirects, cookies.
2. Standardize session/auth coexistence (shared Redis, JWT, or introspection) before routing authenticated traffic to Rust.
3. One DB schema owner; expand-contract only.
4. Shadow reads, then canary writes, with numeric rollback triggers at the proxy.
5. Keep PHP runnable until behavior matching is complete; when a parity test fails on Rust, run it on PHP to tell inherited failures from new ones.

## Sources and attribution

Concepts adapted, in original wording, from: `AsyrafHussin/agent-skills` `laravel-php-to-rust` (MIT) for Laravel -> Laravel-for-Rust mappings and gaps; `erikwang2013/coding-to-rust` `php-to-rust` (no license; ideas only) for the shared-nothing vs long-lived runtime shift and phased incremental order; `anthropics/code-migration-kit-with-claude-code` (Apache-2.0) for the public-surface parity judge. See the repository `NOTICE.md`.
