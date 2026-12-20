---
name: spring-boot-to-rust
description: >-
  Use when migrating or planning to migrate a Java Spring Boot service (Boot
  2.x, 3.x or 4.x; Java 17, 21 or 25 LTS) to Rust, including Spring MVC
  controllers, Spring Data JPA / Hibernate entities and repositories, Spring
  Security, Actuator, scheduled jobs, Maven or Gradle builds, and MySQL or
  PostgreSQL schemas. Detects the Spring Boot, Java, build-tool and database
  versions first, measures a baseline (RAM RSS, p99, cold start, image size),
  inventories the HTTP contract including legacy bugs, compares Axum + SQLx,
  Loco.rs and modernizing the JVM in place (Java 21/25, virtual threads, ZGC,
  GraalVM native image) as counter-proposal, and stops at a user
  plan-validation gate before any code migration. Phase 1 keeps strict 1:1
  parity; phase 2 improvements sit behind a flag. Covers Spring -> Axum
  mapping, JPA/Hibernate -> SQLx (ddl-auto, *_seq tables, naming strategies),
  javax -> jakarta, virtual threads, records and sealed classes, differential
  parity testing, strangler-fig rollout and real benchmarks.
license: MIT
metadata:
  version: "1.1.0"
---

# Spring Boot (Java) to Rust

> In `migration-suite`, add these stack-specific findings to the shared plan. The router owns the single approval gate and selects one implementation owner per wave. Return parity and security evidence to Layer 04.

Plan-first playbook for moving a Spring Boot service to Rust. It follows the same contract as `modernize-backend`: detect, measure, challenge, plan, **get user approval**, then execute. Read-only inspection is allowed before approval; creating target code, scaffolding a Cargo project, or running porting CLIs is not.

## Step 0 — Stack Detection (record every version)

Spring Boot 2.x, 3.x and 4.x differ in the Java baseline (2.x supports Java 8/11/17; 3.x and 4.x require Java 17+ and run on Java 21 and 25 LTS), the namespace (`javax.*` vs `jakarta.*`), Hibernate version and its defaults (ID generation, naming strategies), JSON library defaults, and Spring Security configuration style. Java 21/25 add virtual threads, records, sealed classes and pattern matching. Record the versions from files, not from memory; the version matrix is in [references/modern-java-baseline.md](references/modern-java-baseline.md).

In `migration-suite`, add Spring versions to the existing **Etapa 0 — Cartografía** framework detection table. Log them under `stage: "00-cartografia"` and reuse the cut map and data contracts.

| What | Where to look | Why it matters |
| --- | --- | --- |
| Spring Boot version | `<parent>` `spring-boot-starter-parent` version or `spring-boot-dependencies` BOM in `pom.xml`; `org.springframework.boot` plugin version or `libs.versions.toml` in Gradle; `Spring-Boot-Version` in the built JAR `META-INF/MANIFEST.MF` | 2.x vs 3.x defaults (error JSON, trailing-slash matching, security DSL) |
| Java version | `java.version` / `maven.compiler.release` in `pom.xml`; `toolchain`/`sourceCompatibility` in Gradle; `Build-Jdk-Spec` in MANIFEST.MF | Language features in the source; JVM baseline for benchmark |
| Build tool | `pom.xml` (+ `mvnw`), `build.gradle` / `build.gradle.kts` (+ `gradlew`), multi-module `<modules>` / `settings.gradle` | Maven/Gradle -> Cargo workspace mapping |
| Database engine | JDBC URL in `application.properties`/`application.yml` (including profiles `application-<profile>.*`), driver dependency, `spring.jpa.database-platform` / `hibernate.dialect` | MySQL vs PostgreSQL changes SQLx features, ID generation and types |
| Schema owner | `spring.jpa.hibernate.ddl-auto`, `spring.jpa.generate-ddl`, `spring.flyway.*`, `spring.liquibase.*`, `db/migration/`, `db/changelog/` | Who creates/alters tables; Rust must not become a second schema owner |
| Persistence style | `spring-boot-starter-data-jpa`, `jdbc`, `r2dbc`, MyBatis, jOOQ | Repository mapping |
| Cross-cutting | `spring-boot-starter-security`, `actuator`, `validation`, `springdoc`/Swagger, Lombok, MapStruct, Jackson modules | Parity surface and gaps |

```bash
grep -nE 'spring-boot|<java.version>|maven.compiler|mysql|postgresql|flyway|liquibase' pom.xml build.gradle build.gradle.kts 2>/dev/null
grep -rnE 'ddl-auto|datasource.url|dialect|server.port|server.servlet.context-path|jackson' src/main/resources/ 2>/dev/null
unzip -p target/*.jar META-INF/MANIFEST.MF 2>/dev/null | grep -E 'Spring-Boot-Version|Build-Jdk'
```

The build file may not be at the repository root: search subdirectories first (`find . -maxdepth 3 \( -name pom.xml -o -name 'build.gradle' -o -name 'build.gradle.kts' \)`), and resolve `src/main/resources/` and `target/*.jar` relative to the module directory.

If the project is multi-module, list every module and decide which are in scope (web app, domain, batch jobs, shared libraries). If markers conflict (for example Boot 3 parent with `javax.*` imports left from a partial upgrade), report the conflict before planning.

## Step 1 — Baseline & HTTP Contract Inventory

Measure before translating anything, on a staging copy with representative data:

- **Memory:** RSS of the JVM process (or container memory via `docker stats` / cgroup `memory.current`) at idle after warm-up and under load; heap settings (`-Xmx`, container memory limits).
- **Latency:** p50/p95/p99 per endpoint from access logs, Actuator metrics, or a load run (`oha`, `wrk`, `hey`, k6).
- **Startup:** cold start from process/container start to the first successful response on a read endpoint.
- **Image and artifact size:** Docker image size and JAR size.
- **Database:** queries per request, N+1 from lazy associations, pool settings (HikariCP), missing indexes.
- **Architecture evidence & prioritization (Rules 1 & 2):** Cite `>= 2` distinct `[file:line]` locations per claim for module boundaries, dependency direction, transaction/table boundaries, coupling hotspots, and sync vs async execution. Score candidate endpoints/services by measured metrics (RPS, p99, RSS/CPU, incident rate, change frequency) before proposing a `full_rewrite` — if pain is localized or metrics are `unknown`, prefer a surgical service extraction or modernizing Java in place. Uncited claims are `unknown` and block the gate.

Then inventory the **HTTP contract** exactly as the running service behaves, not as it should behave:

1. Every route: HTTP method, path as declared (including paths written without a leading `/`, class-level `@RequestMapping`, `server.servlet.context-path`), path/query parameters, request body type.
2. Every response: status code on success and on each error path, `Content-Type` (a `String` return is `text/plain`; objects are JSON), body shape, field names and casing, `null` fields present or omitted, list ordering.
3. Default Spring error bodies (`timestamp`, `status`, `error`, `path`), 404 for unknown routes, 405 for wrong methods, 400 for unreadable JSON or type-mismatched path variables. Without a live JVM, also check the subtle defaults table in [references/spring-to-axum.md](references/spring-to-axum.md) (section 5).
4. Legacy bugs that are observable (wrong messages, 500s from `NullPointerException`, `null` bodies with 200). Record each as a **parity bug**: in phase 1 it is reproduced or explicitly approved as a difference.
5. Specify the golden request/response pairs (anonymized fixtures, no real customer data) and the table state after each write; capture them after approval, or before approval only from existing logs or an authorized isolated run.

## Step 2 — Mandatory Target Stack + Counter-Proposal

| Option | Choose when | Trade-offs |
| --- | --- | --- |
| **Rust Axum + SQLx + Tower** (primary) | REST APIs over an existing schema; need explicit control of SQL, JSON shapes and middleware order | Explicit; you write SQL and wire validation, auth and errors yourself. Compile-time checked queries need a live DB or an offline `.sqlx` cache. |
| **Rust Loco.rs** (alternative) | Greenfield-style SaaS that wants SeaORM, migrations, workers, mailers and auth scaffolding | Faster start, more conventions; less direct control over legacy Hibernate schema quirks. |
| **Modernize Java in place** (counter-proposal) | Throughput is fine and RAM is acceptable, the bottleneck is queries/N+1/pool/heap settings, or the team and ecosystem are Java-centric | Upgrade to Java 21/25 LTS and Boot 3/4, enable virtual threads for blocking I/O, use ZGC / Generational ZGC, fix JPA N+1 and indexes, or build a GraalVM native image. Lowest risk; keeps the JVM. Measure this baseline before claiming Rust wins (see modern Java reference). |
| **Hybrid strangler-fig** | Only measured hot paths or density-sensitive services hurt | Keep Spring Boot behind a proxy; move routes or services to Rust one at a time. |

Compare thin Axum + SQLx and batteries-included Loco.rs against 2–3 features over 12–24 months. Label hypothetical features and state when the counter-proposal wins. Include a rough cost model: engineering time, Rust ramp-up, hosting change, and payback versus the measured gain. Do not claim Rust is faster than a measured JVM service; the usual wins are density (RSS, image size, cold start).

## Step 3 — Contract, Data & Four-Bucket Plan

Classify every controller, service, repository, entity, DTO, filter, job, listener and integration using the canonical **four-bucket methodology** in `paradigm-migration-planner` (do not duplicate its rules here). Spring-specific examples:

- **Bucket 1 (Direct 1:1):** CRUD SQL, JSON shapes, HTTP status codes, exact text messages — lock with differential tests.
- **Bucket 2 (Idiomatic redesign):** `@Autowired` -> `AppState`, `@Transactional` -> explicit SQLx transaction, `@ControllerAdvice` -> `IntoResponse`, JPA entities -> SQL — draft a 10–20 line ADR using the existing convention or `DECISIONS.md`.
- **Bucket 3 (Gap needing exit decision):** Spring Security filter chains, Spring Batch, Spring Integration/Kafka, Thymeleaf views, Spring Cloud config/discovery, JPA second-level cache — never drop or stub silently; user picks replace, keep in Java behind the strangler, or deprecate.
- **Bucket 4 (Target-native gain):** Lombok, Tomcat/servlet container, reflection-based DI, committed `target/` artifacts — list under "What NOT to port" for confirmation.

Also decide the **data plan**: one schema owner during coexistence, how IDs are generated (identity, sequence, Hibernate `*_seq` tables), separate databases for A/B comparison, and how credentials move to environment/secret storage.

## Hard Stage-Completion Gates (mandatory — a missing item blocks the gate)

1. **Static dependency graph (leaf-nodes-up).** Before any code is ported, derive the module dependency graph from the Etapa 0 edge list. For Spring, include Maven/Gradle module dependencies, package imports, constructor/`@Autowired` injection, JPA relations and FKs. Cite each edge `[file:line]`. Order cut units first, then modules inside each unit, topologically: leaves (no in-scope dependencies) first; a module is ported only after its dependencies are ported or bridged by an approved gap exit. Collapse cycles into one wave or break them with an ADR-approved seam. Impact ranking decides scope; the graph decides order.
2. **JSONL stage log.** Every stage emits one JSON object per line with exactly `stage`, `file`, `line`, `error_type`, `status`, `detail` — `null` for inapplicable `file`/`line`, `error_type: "none"` on passes, `status` one of `pass|fail|fixed|blocked|skipped|manual` — and ends with a summary line. Before plan approval print it as a fenced `jsonl` block in chat; after approval append to `migration_log.jsonl`. No log, or unresolved `fail`/`blocked` lines, means the stage is not complete.
3. **Uncovered Edge Cases — Manual Testing Before Cutover.** The plan includes this section: scenario, why automation does not cover it, `[file:line]`, manual steps, expected result, owner, status. Check at least `@Scheduled`/batch jobs, `@Async` and transaction propagation, lazy loading and open-in-view, Jackson null/date/time-zone serialization, profile-specific config, filter-chain order, `*_seq` ID allocation under concurrent writers, multipart limits, plus cross-service consistency, partial failure and contract version skew for every cut or bridgeable seam. "None" must list the categories reviewed. Every row must be `passed` or explicitly accepted by the user before cutover.

## Step 4 — User Plan-Validation Gate

Deliver the plan: the Etapa 0 package, detected versions, baseline (or `unknown — measure X` with the method), HTTP contract inventory with parity bugs, target + counter-proposal, four-bucket matrix, dependency graph with wave order, uncovered-edge-cases section, JSONL log, data/schema plan, phase 1 vs phase 2 split, security notes and verification plan.

**Wait for explicit plan approval before migrating code.** In `migration-suite`, this is the router’s single plan gate. After approval, freeze the translation rulebook (JSON naming, null handling, error mapping, date/decimal formats, parity-bug decisions); change it only with user agreement.

## Step 5 — Phase 1 (1:1 parity), then Phase 2 (improvements behind a flag)

- **Phase 1:** reproduce the Java behavior exactly, including observable bugs, legacy messages, `null` serialization and status codes, unless the user approved a difference. Verify each endpoint with the differential tests in [references/parity-and-benchmark.md](references/parity-and-benchmark.md).
- **Phase 2:** improvements (correct messages, 404/409 instead of 500, input validation, auth, CORS, least-privilege DB user, schema fixes) go behind a flag or a new API version, and must not regress phase 1 routes or JSON shapes while the flag is off.

Implementation conventions for the Rust target (aligned with `rust-framework-playbooks` / `maintainable-rust.md` — avoid cloning Java's layered boilerplate):

- **Flat, domain-first modules:** Organize by feature (`src/routes/`, `src/domain/`, `src/db.rs`, `src/error.rs`, `src/config.rs`, `src/app.rs`, `src/main.rs`). Do **not** scaffold empty `controllers/impl/services/dto/mappers` layers or single-impl `Repository<T>` traits.
- **Concrete DB functions first:** Pass `&PgPool` / `&MySqlPool` (or `&mut Transaction<'_, _>`) directly into focused domain/query functions. Introduce a repository trait + in-memory fake **only** when CI cannot run a test database or multiple real storage backends exist, and justify the seam in a concise ADR in `DECISIONS.md`.
- **Parity flag:** `STRICT_PARITY=true` by default for phase 1 legacy behavior; `STRICT_PARITY=false` enables phase 2 behavior without changing routes or JSON shapes.
- **Testing:** Test pure domain logic without a DB, and test HTTP contracts with `tower::ServiceExt::oneshot` against `app.rs` (using DB-backed `#[sqlx::test]` when available, or the ADR-approved fake seam when CI has no database).
- **Compiler is Ground Truth (Rule 5):** Every wave must pass `cargo fmt --check`, `cargo check --workspace --all-targets`, `cargo clippy --workspace --all-targets -- -D warnings`, and `cargo test --workspace`. Fix diagnostics at the root (ownership, lifetimes, types, boundaries) — never silence with `#[allow(...)]`, `.unwrap()` or `.expect()` on runtime paths, or `.clone()` spam.
- **Deliverables:** `db/schema.sql` (exported or inferred Hibernate schema, documented as such), multi-stage `Dockerfile`, side-by-side `docker-compose.yml` with separate databases, `.env.example` with placeholders only, `parity_benchmark.sh`, `README.md`.

Execute in verified waves that follow the graph order, append to the JSONL log and update the edge-case list; run parity and security checks per wave, benchmark both sides with the same method, and finish with a Go/No-Go decision before any cutover. Production deploys, DNS and proxy changes are done only by the user.

## Reference routing

| Need | Read |
| --- | --- |
| Controllers, DI, validation, errors, security/CORS, scheduling, Actuator, builds, Java language traps | [references/spring-to-axum.md](references/spring-to-axum.md) |
| Java 17/21/25 and Boot 2.x/3.x/4.x matrix, `javax` -> `jakarta`, virtual threads, records, sealed classes, stay-on-Java vs Rust decision | [references/modern-java-baseline.md](references/modern-java-baseline.md) |
| Entities, relations, repositories, transactions, migrations, MySQL + Hibernate specifics, credentials/pool | [references/jpa-hibernate-to-sqlx.md](references/jpa-hibernate-to-sqlx.md) |
| Differential testing, exact HTTP contracts, parity bugs, strangler-fig, benchmark instrumentation | [references/parity-and-benchmark.md](references/parity-and-benchmark.md) |
