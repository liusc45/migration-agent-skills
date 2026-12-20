# Source-Stack Guidance

Use this after Stage 0 has identified the current stack. It does not replace
Challenge or the decision matrix. Python (Django, FastAPI, Flask) is covered
in depth in [web_backend.md](web_backend.md); the notes below are for other
common sources.

For each stack: list the usual bottlenecks, try the cheap fixes, then
re-measure. Only then pick a realistic target. A language change will not
fix a missing index, an N+1 query, or a saturated database.

## Node.js (Express / Nest)

### Common bottlenecks

- A CPU-heavy handler (image or PDF work, huge JSON, crypto, templating)
  blocking the event loop and dragging p95 for unrelated requests.
- Missing indexes or N+1 queries hidden behind ORMs (TypeORM, Prisma,
  Sequelize) that look fine on a tiny fixture.
- Process memory growth from caches without bounds, listener leaks, or
  large `node_modules` / debug tooling left in production.
- One process on one core, or a cluster/PM2 setup that multiplies a leak.
- Auth, validation, and rate-limit middleware applied inconsistently
  across Nest modules or ad-hoc Express routers.

### Try first

- Confirm the limiter with a profiler (`clinic`, `0x`, or CPU profiles)
  under representative load — not `/health`.
- Move CPU work off the event loop (worker threads, a job queue, or a
  native addon) and add request timeouts.
- Fix N+1 and indexes; add HTTP/application caching where safe.
- Bound memory: cache caps, streaming instead of buffering large files.
- Tune the process model (cluster size ≈ cores, no extra debug inspectors).
- Upgrade to a current LTS Node and enable any already-supported
  optimizations before introducing a new language.

### Realistic targets

- **`keep_optimize`** for most CRUD and Nest monoliths once queries and
  the event loop are clean.
- **`pyo3_extension` equivalent:** a `napi-rs` (or similar) addon for one
  kernel, keeping the TypeScript API stable.
- **`rewrite_rust_axum` / Go sidecar** for one hot route (webhooks,
  media, a proxy) behind the existing app.
- A full rewrite of a large Nest app is rarely the first move; prefer
  `hybrid_strangler` if several routes must leave Node.

## Ruby on Rails

### Common bottlenecks

- N+1 queries (often visible with `bullet`) and missing indexes.
- Callbacks, `after_commit` fans, and implicit work in model lifecycle
  hooks that make request latency unpredictable.
- MRI memory multiplied by Puma workers × threads; bloated boot from
  gems that should not be in the web process.
- Slow views or serializers allocating huge object graphs.
- Background work (Sidekiq / Solid Queue) competing with web processes
  for the same database pool.

### Try first

- `EXPLAIN ANALYZE`, fix N+1, add indexes, and drop unused callbacks
  from the request path.
- Caching (Russian-doll, HTTP, fragment) where invalidation is understood.
- YJIT on a supported Ruby; fewer, right-sized Puma workers after the
  query work, not before.
- Move heavy work to jobs; give jobs a separate DB pool and queue
  latency SLO.
- Skylight, AppSignal, or `rack-mini-profiler` on a production-like
  dataset, not the development seed.

### Realistic targets

- **`keep_optimize`** is the default for a working Rails product,
  especially when Active Admin / typography of the domain lives in Ruby.
- Extract a hot API or webhook as **`rewrite_rust_axum`** or a small Go
  service; keep Rails on the domain and admin (`hybrid_strangler`).
- **`rewrite_rust_loco`** only if the *core* is moving and the team will
  own SeaORM, jobs, and mailers — Loco is the Rails-shaped option, not a
  sidecar framework.

## PHP (Laravel / Symfony)

### Common bottlenecks

- Eloquent/Doctrine N+1 and missing indexes.
- PHP-FPM worker memory and process count; OPcache off or undersized.
- File-based sessions, caches, or queues locking under load.
- Unbounded uploads, synchronous PDF/image work in the request, or
  chatty HTTP calls to other services.
- Autoload and boot cost on every request when OPcache / preloading
  is misconfigured.

### Try first

- Enable and size OPcache (and preloading if the app supports it).
- Eager-load relations; add indexes; look at slow query logs.
- Redis or an equivalent for sessions, cache, and queues (Horizon
  correctly sized).
- Consider Laravel Octane (Swoole / RoadRunner) only after queries are
  fixed, and measure — it is not free of compatibility surprises.
- Run a current PHP 8.x. Extract CPU-heavy work to a queue.

### Realistic targets

- **`keep_optimize`** for most Laravel/Symfony apps once FPM/OPcache
  and queries are healthy.
- A Rust or Go sidecar for media, search indexing, or a hot webhook
  (`hybrid_strangler`).
- A full rewrite is a last resort: artisan commands, admin, Blade/Twig
  mail, and implicit Eloquent behavior are easy to under-count.

## Spring / Java (JVM RAM trade-off)

### Common bottlenecks

- Heap + metaspace + thread stacks: hundreds of MB to several GB per
  process even when CPU is idle. This is often the *bill*, not p95.
- Connection-pool and JDBC/JPA misuse (lazy N+1, chatty persistence
  context, missing indexes) blamed on "Java is slow."
- Long startup and warmup; bursty tail latency before the JIT settles
  (or after a full GC).
- Over-large allocations, unbounded caches, or too many sidecar
  frameworks on the same JVM.

Throughput can be excellent. A well-tuned Spring or Netty stack may
out-RPS a naive Rust port, especially on database-heavy Fortune-style
workloads. **Do not claim Rust is faster than a measured JVM service.**
Rust, Go, or a native image more often win on *density* (RSS, image
size, cold start), not automatically on raw throughput.

### Try first

- Right-size the heap (and use a modern GC such as G1 or ZGC) from
  production RSS and pause data, not from a default `-Xmx`.
- Fix JPA/JDBC N+1, batch writes, and pool sizes; add indexes.
- Virtual threads (Java 21+) or an already-reactive stack where the
  limiter is blocking I/O — then re-measure.
- Caches with bounds; avoid double caches (app + Hibernate).
- Evaluate GraalVM native image only with a startup/RSS goal and a
  compatibility check; it is not a free lunch.

### Realistic targets

- **`keep_optimize`** when throughput is already fine and RAM is
  acceptable, or when a heap/GC/query pass would cut the bill.
- **`hybrid_strangler`** or a small **`rewrite_rust_axum` / `rewrite_go`**
  sidecar when instance density or cold-start cost is the problem and
  only one slice needs to leave the JVM.
- A full rewrite of a large Spring domain is high-cost. Count Spring
  Security, Batch, admin/Actuator, and the team's Java fluency in
  Challenge. If the JVM's RAM is the invoice, compare "buy more RAM or
  fewer larger nodes" against engineering cost in
  [cost_model.md](cost_model.md) before committing.
- For a dedicated Spring Boot -> Rust playbook (version detection for Boot 2.x/3.x/4.x and Java 17/21/25, Spring -> Axum and JPA/Hibernate -> SQLx mappings, modern-Java counter-proposal, parity and benchmarks), use the standalone `spring-boot-to-rust` skill, bundled in Layer 01 of `migration-suite`.

## .NET (ASP.NET Core)

### Common bottlenecks

- Sync-over-async, unbounded allocations, or EF Core N+1 / missing
  includes and indexes.
- GC pauses on large heaps; accidentally loading huge object graphs
  into memory.
- Mis-sized Kestrel / thread-pool / connection-pool settings.
- A framework or library that looks "already compiled, so it must be
  fast" hiding a database or I/O limiter.

ASP.NET Core and Kestrel are already in the same performance class as
other compiled web stacks on many workloads. A rewrite must beat a
*tuned* .NET baseline, including the runtime's own PGO/tiered
compilation, not a debug build.

### Try first

- EF Core: `AsNoTracking` where safe, explicit includes, compiled
  queries for hot paths, indexes, `EXPLAIN` on the real database.
- Allocation profiles and server GC; streaming for large responses.
- Current LTS runtime, ready-to-run / publish trimmed only when
  measured and compatible.
- Caching and queue extraction for CPU or fan-out work.

### Realistic targets

- **`keep_optimize`** is the usual verdict for a healthy ASP.NET app.
- A Rust/Go sidecar for a kernel the .NET team does not want to own,
  or for a density-sensitive agent.
- Full rewrite only with a measured density, safety, or product reason
  that survives Challenge — not "Rust is faster than C#."

## Go

### Common bottlenecks

- The language is already lean. Limiters are usually lock contention,
  unexpected allocations, a bad SQL pattern, or a chatty design.
- `pprof` would show the issue in an afternoon; a rewrite would not.
- Running many goroutines that each hold memory, or unbounded
  `errgroup` / queue growth.
- A service that is "slow" because of the database or a third-party API.

### Try first

- `pprof` (CPU, heap, mutex, block) under representative load.
- Reduce allocations on the hot path; pool carefully where profiles
  justify it; fix SQL and indexes.
- Timeouts, bounded concurrency, and back-pressure on every outbound
  call.
- Confirm GOMAXPROCS and container CPU limits agree.

### Realistic targets

- **`keep_optimize`** or **`do_nothing`** in most Go → Rust discussions
  whose only argument is performance or RAM.
- A Rust component is sometimes justified by a safety requirement, a
  specific ecosystem (for example a library that is clearly better in
  Rust), or an FFI/hardware agent — not by a generic "Rust is leaner
  than Go" claim. Measure both.
- Team fluency already includes compiled systems. Challenge should
  be *stricter* here: the cheaper fix bar is usually inside the Go
  codebase.

## After the cheap fixes

Re-run the Stage 0 benchmark on the same hardware and payloads. If the
SLO or cost target is now met, the verdict is `keep_optimize` or
`do_nothing`, even if a rewrite was the original request. If a gap
remains, take the new numbers into Challenge and the decision matrix —
do not reuse the pre-optimization baseline to justify a rewrite.
