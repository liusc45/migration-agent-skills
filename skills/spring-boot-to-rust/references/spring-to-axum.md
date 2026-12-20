# Spring Boot -> Axum Mapping

Keep the domain flow and the observable HTTP behavior; rewrite the technical machinery the Spring way no longer applies. Do not rebuild a dependency-injection container, reflection-based mapping, or annotation processors in Rust.

## 1. Controllers and request binding

| Spring | Rust (Axum) | Parity notes |
| --- | --- | --- |
| `@RestController` class | Module with thin handler `async fn`s registered in a `Router` | Handlers only extract inputs, call a service function, and build the response. |
| Class-level `@RequestMapping("/api")` | `.nest("/api", routes)` | Watch `server.servlet.context-path`, which prefixes every route. |
| `@GetMapping`, `@PostMapping`, ... | `get(..)`, `post(..)`, ... in `routing` | Keep method-not-allowed behavior: Spring returns 405 with an **`Allow`** header listing the supported methods and the Boot error JSON; Axum returns 405 when the path matches but the method does not (add `.method_not_allowed_fallback(...)` or per-route fallbacks to reproduce the body and `Allow`). |
| Mapping path without leading `/` (e.g. `@GetMapping("pets/list")`) | Write the path with the leading `/` | Spring MVC normalizes the pattern by adding the leading slash; the effective route has it. Confirm at runtime. |
| `@PathVariable Long id` | `Path<i64>` (Axum 0.8 syntax `/items/{id}`; `/:id` panics in 0.8) | A non-numeric `id` is a type mismatch: Spring returns 400. Map Axum's `PathRejection` to the same status and body. |
| `@RequestParam` | `Query<T>` with `Option` fields for optional params | Missing required params: Spring 400. Default values (`defaultValue`) must be reproduced. |
| `@RequestBody Dto` | `Json<Dto>` | Malformed JSON or type errors: Spring 400 (`HttpMessageNotReadableException`). Axum's `Json` returns **422** for JSON data/type errors (`JsonDataError`), 400 for syntax errors, and 415 for a missing/wrong `Content-Type`; Spring returns 400, 400 and 415 respectively, with the Boot error JSON body (Axum rejections are plain text). Wrap `JsonRejection` in a custom extractor that maps each case to Spring's status and body. |
| `@RequestHeader`, `@CookieValue` | `HeaderMap` / `TypedHeader`, cookie jar from `tower-cookies` if used | |
| Return `String` | `(StatusCode::OK, body)` - plain text | `String` responses are `text/plain`, not JSON. Spring writes `text/plain;charset=UTF-8` (no space), while Axum writes `text/plain; charset=utf-8`; normalize in comparisons. With `Accept: application/json`, Spring content negotiation may serialize the `String` as a JSON string (`application/json`). Record what the real service returns. |
| Return object / `List<T>` | `Json(value)` | Field names and null handling must match Jackson (see section 7). |
| `ResponseEntity<T>` | `(StatusCode, headers, body)` | Reproduce custom status codes and headers. |
| Default success status | 200 OK | Spring MVC answers 200 unless told otherwise, including for `POST` creates. Do not "fix" to 201 in phase 1. |
| Trailing slash | Spring Boot 3 disabled trailing-slash matching by default; Boot 2 matched both | Record which version runs and what `/pets/` returns. |

## 2. Dependency injection -> `AppState`

| Spring | Rust |
| --- | --- |
| `@Component`, `@Service`, `@Repository` beans and component scanning | No container. Build everything in `main` (or a `build_app` function) and pass it explicitly. |
| `@Autowired` constructor injection | `#[derive(Clone)] struct AppState { pool: MySqlPool, config: Arc<Config>, ... }` and `State<AppState>` in handlers |
| `interface` + `Impl` (`IPetService` / `PetService`) | Concrete functions or structs first. Introduce a trait only at a boundary that needs substitution (clock, external API, DB fake in tests). |
| `@Qualifier`, `@Profile` bean selection | Enum for a closed set, generics when fixed at compile time, `dyn Trait` only for runtime choice |
| `@Configuration` `@Bean` methods | Constructor calls in `main` |

`AppState` is cloned per request, so keep heavy members behind `Arc` or use cheap-to-clone handles such as pools.

## 3. Services and transactions

- `@Service` business methods become functions in a service module returning `Result<T, AppError>`.
- `@Transactional` becomes an explicit transaction: `let mut tx = pool.begin().await?;`, pass `&mut *tx` (or a generic executor) to repository functions, then `tx.commit().await?`. Dropping the transaction without commit rolls back.
- Propagation and isolation (`propagation = REQUIRES_NEW`, `isolation = ...`) must be inventoried; nested "transactions" in Spring often join the outer one. Reproduce with explicit transactions or savepoints, and record the decision.
- Read-only transactions and rollback rules (`rollbackFor`) are behavior: list them in the rulebook.
- Self-invocation inside the same class bypasses the Spring proxy, so `@Transactional` there may not apply. Check what the Java code actually does before copying the annotation's intent.

## 4. Errors: `@ControllerAdvice` -> `IntoResponse`

| Spring | Rust |
| --- | --- |
| `@ControllerAdvice` + `@ExceptionHandler(X.class)` | One `enum AppError` with `thiserror`, and `impl IntoResponse for AppError` with an exhaustive `match` that picks status, `Content-Type` and body |
| Unhandled exception -> default Boot error JSON `{"timestamp","status","error","path"}` (fields such as `message` or `trace` appear only with `server.error.include-*` settings, and defaults differ by Boot version). Browser requests with `Accept: text/html` get the HTML Whitelabel error page instead of JSON | Reproduce the default body shape for 500/404/405 if clients or tests see it; `timestamp` is normalized in comparisons |
| `ResponseStatusException`, `@ResponseStatus` | Variant mapped to that status |
| `MethodArgumentNotValidException` (400 with field errors) | Validation error variant rendered in the same shape |
| `HttpMessageNotReadableException` | Custom JSON extractor converts rejections into `AppError` |
| Checked exceptions | `Result` variants |
| Runtime exceptions such as `NullPointerException`, `EmptyResultDataAccessException` (only Spring Data JPA 2.x; 3.x `deleteById` on a missing id does not throw), constraint violations | Usually become 500 in Spring when uncaught. In phase 1, map them to the same status and body instead of "improving" them to 404. Grep catch sites before assuming they propagate. |

## 5. Validation: `@Valid` -> newtypes / `validator`

- Bean Validation annotations (`@NotNull`, `@Size`, `@Email`, `@Min`) become either fallible constructors of newtypes (`Email::parse`) or DTO checks with the `validator` crate.
- Validate at the use-case entry once, then carry typed values.
- If the source has **no** validation, phase 1 accepts the same inputs (empty bodies, null fields, arbitrary lengths). Adding validation is a phase 2 change behind a flag.
- Keep the error status and body that Spring produced for invalid input.

### Subtle Spring Boot defaults that drift without a live JVM

When parity cannot be checked against a running JVM, add these to the contract inventory and to the G3 manual tests:

| Default | Spring behavior | Parity requirement |
| --- | --- | --- |
| `@NotEmpty` | Accepts whitespace-only strings (`"   "`); only `@NotBlank` rejects them | Do not implement `@NotEmpty` as `@NotBlank`. |
| Hibernate Validator `@Email` | Accepts single-label domains (e.g. `a@b`) and restricts local-part characters differently from naive regexes | Match Hibernate Validator's rules; test `a@b` and unusual local parts. |
| Missing/wrong JSON `Content-Type` | `415 Unsupported Media Type`, not `400` | Return `415` with the Boot error JSON body. |
| Unknown route (`404`) / unsupported method (`405`) | Spring `BasicErrorController` JSON body (`timestamp`, `status`, `error`, `path`), plus `Allow` on `405` | Do not return empty or plain-text bodies for router-level `404`/`405`. |
| Login without explicit max-length validation | `200`/`401` even for passwords > 72 bytes | The BCrypt 72-byte cap must not turn login into `400` unless the source did. |

## 6. Security, CORS, scheduling, Actuator, config

| Spring | Rust | Notes |
| --- | --- | --- |
| Spring Security filter chain, `SecurityFilterChain` bean | Tower middleware / layers (`axum::middleware::from_fn`) for authn/authz | Inventory rule order, public matchers, CSRF settings, session vs stateless JWT. Bucket 3 if complex: user decides. |
| Password hashing (`BCryptPasswordEncoder`) | `bcrypt` / `argon2` crates | Existing hashes must keep verifying; keep the same algorithm and cost. |
| `@PreAuthorize`, method security | Explicit checks in handlers/services | |
| `@CrossOrigin`, `CorsConfigurationSource`, `WebMvcConfigurer` | `tower_http::cors::CorsLayer` | Reproduce allowed origins, methods, headers and credentials behavior. |
| Servlet filters, `HandlerInterceptor`, `OncePerRequestFilter` | Tower layers; preserve order and before/after semantics with tests | |
| `@Scheduled(fixedRate/fixedDelay/cron)` | `tokio::time::interval` task, or a cron crate for cron expressions | Interval missed-tick behavior differs; decide deliberately. Multiple instances may run the same job twice unless there is locking. |
| `@Async`, `CompletableFuture` | `tokio::spawn`, `JoinSet` | |
| Actuator `/actuator/health`, `/actuator/metrics`, `/actuator/prometheus` | `/healthz` (liveness) and `/readyz` (readiness, checks DB), `/metrics` via a Prometheus exporter | Keep the Actuator paths as aliases if probes or dashboards call them. |
| `application.yml` + `${ENV}` placeholders + profiles | Environment variables (optionally the `config` crate); secrets never in source | Map every property, including profile overrides. |
| SLF4J + MDC | `tracing` + spans | Avoid logging personal data or secrets. |

## 7. JSON (Jackson) parity

- Field names: Jackson uses JavaBean property names by default; with Lombok getters the JSON name equals the field name as written (for example `id_owner` stays `id_owner`). `@JsonProperty` and naming strategies (`SNAKE_CASE`, etc.) override this. Mirror names with `#[serde(rename = "...")]` or `rename_all`.
- Nulls: Jackson includes `null` fields by default unless `NON_NULL`/`NON_EMPTY` inclusion is configured. In serde, `Option::None` serializes as `null` by default; do not add `skip_serializing_if` unless Java omitted the field.
- Missing vs null vs unknown fields: by default Jackson treats a missing property as `null`. **Spring Boot disables `FAIL_ON_UNKNOWN_PROPERTIES` by default, so unknown request fields are ignored** (plain Jackson without Boot fails on them). Serde also ignores unknown fields by default; do not add `deny_unknown_fields` unless Java rejected them.
- Type coercion: Jackson is lenient by default and may accept a JSON number for a `String` field or a numeric string for a numeric field, while serde is strict and rejects them. Record this as a phase 1 difference for the user to approve, or write custom deserializers for parity.
- Dates: `java.time` formats depend on `jackson-datatype-jsr310` and `WRITE_DATES_AS_TIMESTAMPS`; capture real outputs.
- Numbers: `BigDecimal` -> `rust_decimal` (never `f64` for money); check scale in output.

## 8. Maven / Gradle -> Cargo

| Java build | Cargo |
| --- | --- |
| `pom.xml` / `build.gradle(.kts)` | `Cargo.toml` |
| Multi-module Maven / Gradle project | Cargo workspace with one crate per module that has a reason to be separate |
| BOM / dependency management | Workspace `[workspace.dependencies]` |
| `mvn package` / `gradle bootJar` | `cargo build --release` |
| `mvn test` / `gradle test` | `cargo test` |
| Surefire/Failsafe, profiles | `cargo test` targets, Cargo features |
| Checkstyle / SpotBugs / Sonar | `cargo fmt --check`, `cargo clippy` |
| Committed `target/` or JARs | Never commit `target/`; add it to `.gitignore` |

The Maven/Gradle project may be **nested** in a subdirectory (for example `repo/app/pom.xml` with `docker-compose.yml` at the repository root). Locate `pom.xml`/`build.gradle*` with `find . -name pom.xml -o -name 'build.gradle*'` before running detection commands.

Typical dependency set: `axum`, `tokio`, `sqlx` (with `runtime-tokio`, `mysql` or `postgres`, optionally `macros`, `migrate`), `serde`, `serde_json`, `tower-http`, `tracing`, `tracing-subscriber`, `thiserror`.

## 9. Java language traps that break parity silently

| Trap | What differs | What to do |
| --- | --- | --- |
| Nulls everywhere | Any reference can be `null`; Jackson writes `null`; `Optional` is rare in legacy DTOs | Model real absence as `Option<T>`; never turn an invalid state into silent `Option` handling that changes responses. |
| `findById(id).orElse(null)` | Returns `null`. When a `@RestController` method returns Java `null`, Spring MVC writes an **empty 0-byte body with 200 and no `Content-Type`**, not the JSON literal `null`. In Rust return an empty body (e.g. `(StatusCode::OK, ())`); never `Json(Option::<T>::None)`, which writes `null` with `application/json`. If the `null` is dereferenced later it causes NPE -> 500 | Reproduce the observed status and body in phase 1; fix in phase 2. |
| NPE in stream filters or DTO mapping (`x.getA().equalsIgnoreCase(..)`, `pet.getOwner().getName()`) | One `null` value makes the whole request fail with 500 | Include fixtures with `null` fields; decide parity vs fix with the user. |
| Case-insensitive comparisons | `equalsIgnoreCase` follows Java case rules | Use a comparison that matches for the data in scope; test accented characters if relevant. |
| Integer overflow | Java wraps silently; Rust panics in debug and wraps in release | Choose `wrapping_*` to reproduce Java, or checked arithmetic with a new error path only if approved. |
| Strings are UTF-16 | `length()`, `charAt`, `substring` count UTF-16 code units; Rust `str` is UTF-8 indexed by bytes | Audit every index/length use; test with characters outside the BMP (emoji). |
| `equals`/`hashCode` | Hand-written Java equality may compare a subset of fields | Do not blindly derive `PartialEq`/`Hash` where Java compared a subset. |
| Collection ordering | `HashMap` iteration order is unspecified; `LinkedHashMap` keeps insertion order; lists from `findAll` without `ORDER BY` have no guaranteed order | Normalize list order in comparisons; preserve order where the API guarantees it. |
| Entity passed as request body including the id | Client-supplied ids may overwrite rows on `POST` (`save` merges when id is set) | Reproduce in phase 1 if observable; restrict in phase 2. |
