# Modern Java Baseline: Java 17 / 21 / 25 and Spring Boot 2.x / 3.x / 4.x

Use this reference in Step 0 (detection) and Step 2 (counter-proposal). The fair comparison for a migration is not "old Java vs Rust" but "**modernized Java vs Rust**", measured on the same workload.

## 1. Version matrix

| Line | Java baseline | Namespace | Notes for the migration |
| --- | --- | --- | --- |
| Spring Boot 2.x (Spring Framework 5) | Java 8, 11, 17 | `javax.*` (Servlet, Persistence, Validation) | Trailing-slash matching on by default; Spring Security 5 config style (`WebSecurityConfigurerAdapter` deprecated in 5.7). |
| Spring Boot 3.x (Spring Framework 6) | Java 17+ | `jakarta.*` | Trailing-slash matching off by default; Security 6 lambda DSL; Hibernate 6. Virtual threads opt-in from Boot 3.2 with Java 21+. |
| Spring Boot 4.x (Spring Framework 7) | Java 17 minimum, supported up to Java 25 | `jakarta.*` | Modularized starters; Jackson 3 is the default JSON library (package `tools.jackson`, annotations stay `com.fasterxml.jackson.annotation`). Check JSON defaults if the contract depends on Jackson 2 behavior. |

| Java LTS | Relevant features | Migration impact |
| --- | --- | --- |
| **17** | Records, sealed classes, pattern matching for `instanceof`, text blocks | DTOs may be records; model closed hierarchies as Rust enums. |
| **21** | Virtual threads (final), pattern matching for `switch`, record patterns, sequenced collections | Concurrency model may rely on cheap blocking threads; see section 3. |
| **25** | Virtual threads no longer pinned by `synchronized` (since 24), compact object headers, generational ZGC only | Fewer scaling traps for virtual threads; low-pause GC available without tuning flags beyond `-XX:+UseZGC`. |

Detect with the build files and the runtime: `java -version`, `<java.version>`, toolchain config, and a grep for `javax.persistence`, `javax.servlet` or `javax.validation` imports under `src/main/java`.

## 2. `javax.*` -> `jakarta.*`

- Boot 3/4 use Jakarta EE namespaces: `javax.persistence` -> `jakarta.persistence`, `javax.servlet` -> `jakarta.servlet`, `javax.validation` -> `jakarta.validation`.
- This is a package rename; it does not change the HTTP contract by itself. It does matter for third-party libraries: a library still compiled against `javax.*` will not work on Boot 3/4 without a Jakarta-compatible release.
- A mixed codebase (Boot 3 parent with leftover `javax.*` imports, or `javax` dependencies) signals an incomplete upgrade. Report it; do not assume either behavior.
- When the counter-proposal is "upgrade Java in place", include the `javax` -> `jakarta` step and library compatibility in its cost.

## 3. Virtual threads (Project Loom)

| Aspect | Java | Rust equivalent / decision |
| --- | --- | --- |
| Model | Virtual threads (Java 21+) let blocking code (JDBC, HTTP clients) scale to many concurrent requests with a thread-per-request style | Tokio tasks are cooperative and async; blocking calls must not run on runtime worker threads. |
| Enablement | `spring.threads.virtual.enabled=true` (Boot 3.2+), requires Java 21+ | Not applicable; Axum handlers are async by default. |
| Pinning | On Java 21-23 a virtual thread inside `synchronized` that blocks pins its carrier thread; fixed for `synchronized` in Java 24 (JEP 491) | Holding a `std::sync::MutexGuard` across `.await` blocks the worker; use `tokio::sync::Mutex` only when needed, or keep critical sections short and non-await. |
| Blocking JDBC | Fine on virtual threads | SQLx is async; CPU-heavy or blocking library calls go to `tokio::task::spawn_blocking`. |
| `ThreadLocal` context (MDC, security context, request scope) | Works but costly with millions of virtual threads; scoped values are the newer option | Request context via extensions/extractors or `tracing` spans. |

If the Java service uses virtual threads, the baseline must be measured **with them enabled**, otherwise the Java side is understated.

## 4. Records, sealed classes and pattern matching

| Java | Rust | Notes |
| --- | --- | --- |
| `record` DTO | `struct` with `#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]` | Records are immutable and have value equality; accessors are `name()`, and Jackson serializes record components by name. Compact constructors with validation map to `TryFrom`. |
| `sealed interface` / `sealed class` with `permits` | `enum` with one variant per permitted subtype | Exhaustiveness is checked by the compiler on both sides when using `switch`/`match`. |
| Pattern matching `switch` with type patterns and guards | `match` with patterns and `if` guards | Preserve branch order and default behavior. |
| Record patterns (Java 21) | Struct/enum destructuring | |
| Polymorphic JSON (`@JsonTypeInfo`, `@JsonSubTypes`) | `#[serde(tag = "...")]` / `untagged` / `adjacently tagged` enums | Match the discriminator property name and values exactly. |
| Text blocks | Raw strings | Only relevant if SQL or templates are embedded. |

JPA entities cannot be records (entities need a no-arg constructor and mutability), so records usually appear as DTOs, projections or configuration properties.

## 5. Stay on modern Java or migrate to Rust?

Always cost the **modernize-in-place** path before recommending Rust:

| Option | What it changes | Measure |
| --- | --- | --- |
| Upgrade to Java 21 or 25 LTS (and Boot 3/4 if on 2.x) | Supported runtime, newer GC, language features | Same baseline metrics before/after |
| Virtual threads (Java 21+) | Higher concurrency for blocking I/O workloads without reactive rewrite | Throughput and p99 under concurrent blocking load |
| ZGC / Generational ZGC (`-XX:+UseZGC`) | Lower pause times, steadier tail latency | p99/p999 and GC logs |
| Right-size heap and container limits, fix N+1/indexes/pool | Often removes the real bottleneck | RSS, queries per request |
| GraalVM Native Image (Spring AOT) | Faster startup and lower memory; needs reachability metadata for reflection, and build time grows | Cold start, RSS, image size, compatibility of reflection-heavy libraries |
| Rust (Axum + SQLx) | No GC, single small binary, compile-time checks | Same metrics, plus engineering cost and team ramp-up |

Decision guide:

- **Prefer staying on modern Java** when the bottleneck is the database or configuration, the team is Java-centric, the service depends heavily on the Spring ecosystem (Security, Batch, Integration, Cloud), or an upgrade + tuning + native image already meets the density/startup/latency goal.
- **Prefer Rust** when measured density (RSS per instance, image size, cold start) or predictable tail latency remains a problem after the modernized Java baseline, for many small instances or scale-to-zero workloads, or when long-term safety and a single static binary are explicit goals.
- **Prefer strangler-fig** when only a few hot or density-sensitive components justify leaving the JVM.

Report the comparison with numbers from the same method (see [parity-and-benchmark.md](parity-and-benchmark.md)). If the modernized Java baseline was not measured, say "unknown - measure" instead of assuming Rust wins.
