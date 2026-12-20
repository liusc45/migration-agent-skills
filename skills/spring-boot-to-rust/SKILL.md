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

Plan-first playbook for moving a Spring Boot service to Rust. It follows the same contract as `modernize-backend`: detect, measure, challenge, plan, **get user approval**, then execute. Read-only inspection is allowed before approval; creating target code, scaffolding a Cargo project, or running porting CLIs is not.

## Step 0 — Stack Detection (record every version)

Spring Boot 2.x, 3.x and 4.x differ in the Java baseline (2.x supports Java 8/11/17; 3.x and 4.x require Java 17+ and run on Java 21 and 25 LTS), the namespace (`javax.*` vs `jakarta.*`), Hibernate version and its defaults (ID generation, naming strategies), JSON library defaults, and Spring Security configuration style. Java 21/25 add virtual threads, records, sealed classes and pattern matching. Record the versions from files, not from memory; the version matrix is in [references/modern-java-baseline.md](references/modern-java-baseline.md).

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

Then inventory the **HTTP contract** exactly as the running service behaves, not as it should behave:

1. Every route: HTTP method, path as declared (including paths written without a leading `/`, class-level `@RequestMapping`, `server.servlet.context-path`), path/query parameters, request body type.
2. Every response: status code on success and on each error path, `Content-Type` (a `String` return is `text/plain`; objects are JSON), body shape, field names and casing, `null` fields present or omitted, list ordering.
3. Default Spring error bodies (`timestamp`, `status`, `error`, `path`), 404 for unknown routes, 405 for wrong methods, 400 for unreadable JSON or type-mismatched path variables.
4. Legacy bugs that are observable (wrong messages, 500s from `NullPointerException`, `null` bodies with 200). Record each as a **parity bug**: in phase 1 it is reproduced or explicitly approved as a difference.
5. Capture golden request/response pairs (anonymized fixtures, no real customer data) and the table state after each write.

## Step 2 — Mandatory Target Stack + Counter-Proposal

| Option | Choose when | Trade-offs |
| --- | --- | --- |
| **Rust Axum + SQLx + Tower** (primary) | REST APIs over an existing schema; need explicit control of SQL, JSON shapes and middleware order | Explicit; you write SQL and wire validation, auth and errors yourself. Compile-time checked queries need a live DB or an offline `.sqlx` cache. |
| **Rust Loco.rs** (alternative) | Greenfield-style SaaS that wants SeaORM, migrations, workers, mailers and auth scaffolding | Faster start, more conventions; less direct control over legacy Hibernate schema quirks. |
| **Modernize Java in place** (counter-proposal) | Throughput is fine and RAM is acceptable, the bottleneck is queries/N+1/pool/heap settings, or the team and ecosystem are Java-centric | Upgrade to Java 21/25 LTS and Boot 3/4, enable virtual threads for blocking I/O, use ZGC / Generational ZGC, fix JPA N+1 and indexes, or build a GraalVM native image. Lowest risk; keeps the JVM. Measure this baseline before claiming Rust wins (see modern Java reference). |
| **Hybrid strangler-fig** | Only measured hot paths or density-sensitive services hurt | Keep Spring Boot behind a proxy; move routes or services to Rust one at a time. |

Include a rough cost model: engineering time, Rust ramp-up, hosting change, and payback versus the measured gain. Do not claim Rust is faster than a measured JVM service; the usual wins are density (RSS, image size, cold start).

## Step 3 — Contract, Data & Four-Bucket Plan

Classify every controller, service, repository, entity, DTO, filter, job, listener and integration:

| Bucket | Meaning | Plan requirement |
| --- | --- | --- |
| **1. Direct 1:1** | Same contract in Rust (routes, CRUD SQL, JSON, status codes, text messages) | Port faithfully; lock with differential tests. |
| **2. Idiomatic redesign** | Same intent, different mechanism (`@Autowired` -> `AppState`, `@Transactional` -> explicit transaction, `@ControllerAdvice` -> `IntoResponse`, JPA -> SQL) | Redesign; record an ADR. |
| **3. Gap needing exit decision** | No direct Rust equivalent or heavy framework (Spring Security filter chains, Spring Batch, Spring Integration/Kafka, Thymeleaf views, Spring Cloud config/discovery, JPA second-level cache) | Never drop or stub silently; user picks replace, keep in Java behind the strangler, or deprecate. |
| **4. Target-native gain** | Rust removes old code (Lombok, Tomcat, servlet container, reflection-based DI, committed `target/` artifacts) | List under "What NOT to port" for confirmation. |

Also decide the **data plan**: one schema owner during coexistence, how IDs are generated (identity, sequence, Hibernate `*_seq` tables), separate databases for A/B comparison, and how credentials move to environment/secret storage.

## Step 4 — User Plan-Validation Gate

Deliver the plan: detected versions, baseline (or "unknown - measure" with the method), HTTP contract inventory with parity bugs, target + counter-proposal, four-bucket matrix, data/schema plan, phase 1 vs phase 2 split, security notes and verification plan.

**Stop and wait for explicit user approval. NO code migration until the user approves the plan.** After approval, freeze the translation rulebook (JSON naming, null handling, error mapping, date/decimal formats, parity-bug decisions); change it only with user agreement.

## Step 5 — Phase 1 (1:1 parity), then Phase 2 (improvements behind a flag)

- **Phase 1:** reproduce the Java behavior exactly, including observable bugs, legacy messages, `null` serialization and status codes, unless the user approved a difference. Verify each endpoint with the differential tests in [references/parity-and-benchmark.md](references/parity-and-benchmark.md).
- **Phase 2:** improvements (correct messages, 404/409 instead of 500, input validation, auth, CORS, least-privilege DB user, schema fixes) go behind a flag or a new API version, and must not regress phase 1 routes or JSON shapes while the flag is off.

Implementation conventions for the Rust target (adapt names to the project, keep them consistent):

- **Modules:** `src/config.rs`, `src/db.rs` (pool), `src/models.rs`, `src/dto.rs`, `src/repositories/` (a trait with a SQLx implementation and an in-memory fake), `src/services/`, `src/handlers/` (or `routes/`), `src/error.rs`, `src/app.rs` (router builder used by `main` and by tests), `src/main.rs`.
- **Parity flag:** `STRICT_PARITY=true` by default for phase 1 legacy behavior; `STRICT_PARITY=false` enables phase 2 behavior without changing routes or JSON shapes.
- **Tests without a database:** handler and contract tests use `tower::ServiceExt::oneshot` against the router built with the in-memory repository fake, so `cargo test` runs in CI without MySQL/PostgreSQL. Add DB-backed tests separately when a database is available.
- **Deliverables:** `db/schema.sql` (exported or inferred Hibernate schema, documented as such), multi-stage `Dockerfile`, side-by-side `docker-compose.yml` with separate databases, `.env.example` with placeholders only, `parity_benchmark.sh`, `README.md`.

Execute in verified waves, run parity and security checks per wave, benchmark both sides with the same method, and finish with a Go/No-Go decision before any cutover. Production deploys, DNS and proxy changes are done only by the user.

## Reference routing

| Need | Read |
| --- | --- |
| Controllers, DI, validation, errors, security/CORS, scheduling, Actuator, builds, Java language traps | [references/spring-to-axum.md](references/spring-to-axum.md) |
| Java 17/21/25 and Boot 2.x/3.x/4.x matrix, `javax` -> `jakarta`, virtual threads, records, sealed classes, stay-on-Java vs Rust decision | [references/modern-java-baseline.md](references/modern-java-baseline.md) |
| Entities, relations, repositories, transactions, migrations, MySQL + Hibernate specifics, credentials/pool | [references/jpa-hibernate-to-sqlx.md](references/jpa-hibernate-to-sqlx.md) |
| Differential testing, exact HTTP contracts, parity bugs, strangler-fig, benchmark instrumentation | [references/parity-and-benchmark.md](references/parity-and-benchmark.md) |
