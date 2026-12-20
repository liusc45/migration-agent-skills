# CodeIgniter 3 -> Rust

Use this reference **only** when Step 0 detected CI3 (`system/core/CodeIgniter.php`, `application/config/config.php`). Do not apply CI4 names such as `BaseController`, Filters, Entities or Shield here.

## 1. CI3 layout inventory

| CI3 location | What to inventory |
| --- | --- |
| `application/config/routes.php` | `$route['default_controller']`, `$route['404_override']`, custom routes, `$route['translate_uri_dashes']`, HTTP-verb routes (`$route['api/x']['post']`) |
| `application/config/config.php` | `base_url`, `index_page`, `uri_protocol`, `csrf_protection`, `csrf_token_name`, `csrf_cookie_name`, `sess_*`, `encryption_key`, `cookie_*`, `global_xss_filtering` |
| `application/config/autoload.php` | Autoloaded libraries, helpers, models, config files, packages (implicit dependencies) |
| `application/config/hooks.php` | Enabled hooks and their classes |
| `application/config/database.php` | Driver, charset/collation, `db_debug`, `stricton`, multiple connection groups |
| `application/controllers/`, `core/MY_Controller.php` | Controllers and base-class behavior |
| `application/models/`, `libraries/`, `helpers/`, `third_party/` | Data access, custom libraries, helper functions, vendored packages |
| `application/views/` | Server-rendered templates, layout conventions |
| `application/modules/` (HMVC) | Module boundaries |

Implicit routing matters: without a custom route, `/products/edit/5` maps to `Products::edit(5)`. Enumerate controller public methods (excluding those starting with `_` and constructors) so the parity judge covers URLs that never appear in `routes.php`.

## 2. Controllers, base classes and hooks -> Axum routers + Tower layers

- `CI_Controller` subclasses become handler modules; each public action becomes an Axum handler.
- `MY_Controller` (and chains like `Admin_Controller extends MY_Controller`) usually run auth checks, load the current user, set locale, or share view data in `__construct()`. Move each responsibility into a Tower layer or an Axum extractor (for example `AuthUser`), and keep the same failure behavior (redirect to login, 401, 403, or flash message).
- Hooks (`pre_system`, `pre_controller`, `post_controller_constructor`, `post_controller`, `display_override`, `cache_override`, `post_system`) run globally in a fixed order. List every hook with its side effects (maintenance mode, logging, output rewriting, profiling) and map it to ordered middleware. `display_override` that rewrites output becomes a response-mapping layer.
- `$route['404_override']` becomes a custom fallback handler; match its status code and body.

```rust
let app = Router::new()
    .route("/admin/products", get(admin::products::index))
    .route_layer(middleware::from_fn_with_state(state.clone(), require_admin))
    .route("/products/{id}", get(products::show)) // Axum 0.8+; use /:id only on Axum 0.7
    .fallback(not_found_override)
    .layer(TraceLayer::new_for_http())
    .with_state(state);
```

## 3. `get_instance()` super-object and autoloading -> explicit `AppState`

CI3 loads libraries, models and helpers onto one super-object; `get_instance()` reaches it from anywhere (libraries, helpers, hooks, views). This hides dependencies.

- Replace with an `AppState` struct holding the DB pool, typed config, HTTP clients, mailer, cache and template engine, cloned into handlers (`Arc` inside).
- Helpers (procedural functions such as `url_helper`, `form_helper`, `date_helper`) become plain Rust functions or small modules; list which are autoloaded to find hidden usage.
- Libraries that keep request state (for example a cart or a loaded user) must not become global mutable state; pass them explicitly or store per-request data in request extensions.
- Config loaded with `$this->config->load('x')` becomes typed config read once at startup from environment variables; never read config ad hoc at runtime.

## 4. HMVC (`MX_Controller`, `modules/`) -> Cargo workspace crates

- Each `application/modules/<name>/` (controllers, models, views, libraries) maps to a workspace crate, for example `crates/module-billing`.
- Shared code goes to `crates/common` (types, errors, `AppState` traits).
- HMVC allows `Modules::run('module/controller/method')` calls across modules and module-relative loading. Record these cross-module calls; they become direct function calls or trait calls between crates, and circular calls must be broken by moving shared logic to `common`.
- Module routes (`$route['admin'] = 'admin/dashboard'`) must be preserved exactly.

## 5. Database: Query Builder, raw SQL, transactions

- `$this->db->select()->from()->join()->where()->get()` and `$this->db->query($sql)` become `sqlx` queries (`query!`/`query_as!` for compile-time checks, `QueryBuilder` for dynamic filters) or `sea-orm`.
- Keep the SQL semantics: CI3 escapes values in `where()` but passes raw fragments in some calls (`where('...', NULL, FALSE)`, `select(..., FALSE)`, `order_by` with raw strings). Audit every raw fragment for injection and for MySQL-specific syntax.
- Active Record state is sticky in CI3 unless reset; chained calls that accidentally reuse state are a common bug. Translate the **intended** query, and confirm with the parity judge.
- Transactions: `trans_start()`/`trans_complete()` group queries and roll back on any failure; `trans_strict(FALSE)` changes failure handling in nested transactions; `trans_begin()`/`trans_commit()`/`trans_rollback()` are manual. Map each to `let mut tx = pool.begin().await?; ... tx.commit().await?;` with explicit rollback on error paths. Nested CI transactions are emulated with flags, not real savepoints, unless savepoints are used explicitly.
- Multiple connection groups (`$this->load->database('reports', TRUE)`) become separate pools.
- MySQL/MariaDB quirks: `ONLY_FULL_GROUP_BY` differences, zero dates (`0000-00-00`) that fail to decode into date types, `TINYINT(1)` used as boolean, `DECIMAL` money columns that must map to `rust_decimal::Decimal` (never `f64`), unsigned integers, `latin1` vs `utf8mb4` charset, and `sql_mode` differences.

## 6. Sessions (`ci_sessions`) and CSRF

- CI3 session drivers: files (`sess_save_path`), database (table `ci_sessions` with columns `id`, `ip_address`, `timestamp`, `data`), Redis, or Memcached. The cookie name defaults to `ci_session`.
- File and DB session `data` is PHP session-serialized (`key|serialized_value` pairs), not JSON. A Rust service that reads legacy sessions must parse that format (including `__ci_last_regenerate` and flash-data keys such as `__ci_vars`) or move sessions to a shared store before cutover.
- Flashdata lives for one request and tempdata expires by timestamp; reproduce both semantics if the UI depends on them.
- Session regeneration (`sess_regenerate_destroy`, `sess_time_to_update`) must keep the same fixation protection.
- CSRF: when `csrf_protection` is TRUE, CI3 checks a token in POST (field `csrf_test_name` by default, configurable) against the cookie `csrf_cookie_name`; token regeneration (`csrf_regenerate`) and `csrf_exclude_uris` change behavior. Match cookie/field names, exclusions and the 403 response during coexistence.
- Cookie signing/encryption uses `encryption_key`; if cookies are encrypted (`sess_encrypt_cookie` in older versions or the Encryption library), Rust must use the same algorithm or sessions must be migrated.

## 7. Form validation -> `validator` / `garde`

- `$this->form_validation->set_rules('email', 'Email', 'required|valid_email|is_unique[users.email]')` rules become declarative validation on request DTOs.
- Database-backed rules (`is_unique`, `edit_unique` callbacks) need an async DB check in the handler/service, not in the derive macro.
- Callback rules (`callback_check_x`) become plain functions.
- Match error output: CI3 returns the form view with `validation_errors()` HTML, or JSON for AJAX endpoints. Keep field names, messages and status codes.
- `set_value()`/`set_select()` repopulation is UI behavior; snapshot it if views stay server-rendered.

## 8. Uploads, email, caching, views

- **Upload library:** `$this->upload->do_upload('userfile')` enforces `allowed_types`, `max_size`, `max_width/height`, `encrypt_name`, `overwrite`. In Rust (Axum `Multipart`), enforce size limits, verify content by magic bytes (not only extension or client MIME), generate server-side names, and reject path separators in filenames.
- **Email library:** SMTP/sendmail settings become a Rust mailer (for example `lettre`); keep templates, from/reply-to and HTML vs text mode.
- **Caching:** CI3 cache drivers (file, Redis, Memcached, dummy) and output caching (`$this->output->cache(n)`) become a cache crate or Redis client; page-cache keys derived from URLs must match if caches are shared during coexistence.
- **Views:** `$this->load->view('page', $data)` renders PHP templates. Options: keep the PHP UI and expose JSON from Rust; build a separate frontend; or render server-side with Askama or Tera. `$this->parser` templates and view partials need explicit equivalents. Escape output the way `html_escape()` did.
- **Pagination library:** keep `per_page`, page-in-URI vs query-string mode, and link markup if HTML is compared.

## 9. PHP loose typing traps

- `"0"` is falsy in PHP, so `if (!$value)` treats the string `"0"` as empty; in Rust compare explicitly.
- Numeric strings compare loosely (`"10" == 10`, `"abc" == 0` in PHP < 8); PHP 8 changed string/number comparison. Record the PHP version.
- `json_encode` of an empty PHP array yields `[]`, but an empty associative array also yields `[]`; objects yield `{}`. Define empty-collection shapes in the parity judge.
- `json_encode` may emit numbers as strings depending on options (`JSON_NUMERIC_CHECK`) and DB drivers returning all columns as strings. Decide per field and lock it in tests.
- `NULL`, empty string and missing form fields are often conflated by `$this->input->post()`; model the difference with `Option` and explicit defaults.
- Dates: CI3 apps often store local time without timezone; store UTC in Rust and convert on output to match legacy formats.

## 10. CI3 -> Rust mapping summary

| CI3 | Rust target | Trap to check |
| --- | --- | --- |
| `CI_Controller`, `MY_Controller`, hooks | Axum routers + ordered Tower layers | Constructor side effects, redirects vs 401 |
| `get_instance()`, autoload, helpers | `AppState` DI + plain functions | Hidden dependencies from autoload |
| HMVC modules | Workspace crates | Cross-module `Modules::run` calls |
| Query Builder, raw SQL, `trans_*` | `sqlx` / `sea-orm`, explicit transactions | Raw fragments, nested transaction flags |
| `ci_sessions`, CSRF | Session middleware, shared store or bridge | PHP session serialization, token names |
| `form_validation` | `validator` / `garde` + async DB rules | Error body shape |
| Upload, email, cache libraries | Multipart + validation, `lettre`, Redis/cache crate | MIME trust, cache keys |
| Views, parser | JSON + frontend, Askama / Tera | HTML parity, escaping |
| Loose typing | Strong types, explicit conversions | `"0"`, `[]` vs `{}`, numeric strings |
