# Parity Verification & Benchmark

Test-first differential verification: the Java service is the oracle in phase 1. A route is "ported" only when the differential judge passes on it, after approved differences.

## 1. Test-first differential loop

1. Start the original Spring Boot service (Docker Compose or local) against a disposable database.
2. Record golden master cases from Java **before** writing Rust: request (method, path, headers, body), response (status, `Content-Type`, body), and table state after writes.
3. Write the differential cases as executable tests or a replay script.
4. Implement the Rust endpoint, run the same cases against Rust on its own database with the same schema and seed, and diff.
5. Every difference is either fixed in Rust or recorded as an approved difference with the user's decision.

If the source has JUnit/Spring tests, use them as characterization input: they encode expected behavior. Mockito-heavy tests do not port, but the behavior they pin does.

## 2. Exact HTTP contract rules

| Aspect | Rule |
| --- | --- |
| Status codes | Exact match, including 200 on `POST` creates if Spring returned 200, and 500 where Java threw uncaught exceptions. |
| 4xx vs 5xx | Spring returns 400 for unreadable JSON, missing required params and type-mismatched path variables; 404 for unknown routes; 405 for unsupported methods. Compare Axum's default rejections, which differ, and map them. |
| `Content-Type` | `String` returns are `text/plain`; objects/lists are `application/json`; default error bodies are JSON. |
| JSON `null` | Compare presence of `null` fields; Jackson includes them by default. |
| Field names and casing | Exact match. |
| Key order and whitespace | Normalize (canonicalize JSON) unless order is a documented contract. |
| List order | If Java has no `ORDER BY`, order is not guaranteed: sort both sides by a stable key before comparing, and document it. |
| Text messages | Exact match, including wrong or legacy messages. |
| Routes without leading `/` | Spring adds the leading slash to the pattern; confirm the effective path by calling it. Singular/plural and spelling are kept as-is. |
| Error body | Default Boot error JSON `timestamp`, `status`, `error`, `path`; normalize `timestamp`. |
| Headers | Ignore `Date`, `Server`; compare contract headers. |

## 3. Parity bugs (phase 1) vs fixes (phase 2)

Typical observable bugs in legacy Spring CRUD services:

- Edit endpoint returning a "deleted" message.
- `findById(...).orElse(null)` producing an **empty 0-byte body with 200 and no `Content-Type`** (not the JSON literal `null`). Compare raw body bytes so an empty body and `null` are not treated as equal.
- `deleteById` on a missing id -> 500 in Spring Data JPA 2.x (Boot 2.x), but a silent no-op with the normal 200 success response in Spring Data JPA 3.0+ (Boot 3.x/4.x). Check the version before choosing.
- Deleting a parent that still has children -> FK violation -> 500.
- `NullPointerException` in filters or DTO mapping when a field or relation is `null` -> 500.
- `@OneToOne` unique constraint rejecting a second child for the same parent -> 500.

For each: reproduce it in phase 1, or get explicit approval to differ. Fixes (404/409 instead of 500, corrected messages, validation) belong to phase 2 behind a flag or a new API version.

Minimum case matrix for a CRUD service: empty list; create; list after create; update existing; update missing id; update null id; delete existing; delete missing; relation constraints; filters with mixed case and `null` fields; combined DTOs with and without related rows; unknown route; wrong method; invalid JSON; empty body.

## 4. Normalization

- Canonicalize JSON key order and whitespace.
- Replace Spring error `timestamp` with a placeholder.
- Normalize generated ids when the two sides use separate databases and id sequences differ; compare structure otherwise.
- Never normalize status codes, text messages or `null` presence.

Exit criteria (proposal for user approval): 100% match on contract cases after approved differences, and zero unexplained differences.

## 5. Strangler-fig rollout

- Put a reverse proxy (Caddy, Nginx, or a gateway) in front; route by path to Java or Rust.
- Move read-only endpoints first, then writes.
- Keep **one schema owner** during coexistence. If both write the same database, agree on ID generation (identity vs Hibernate sequence tables) before routing writes to Rust.
- Share authentication: Rust must accept the same tokens/sessions/cookies as Java, or auth stays in Java at the edge.
- Keep a rollback route: switching a path back to Java is a proxy config change made by the user.
- Shadow mode (optional): mirror requests to Rust and compare responses without serving them.

## 6. Benchmark instrumentation (real measurements only)

Measure both implementations on the same machine, same database engine/version, same resource limits, same dataset. Report every number with method, repetitions and conditions; never report estimated gains.

| Metric | Method |
| --- | --- |
| RAM RSS idle and under load | `docker stats --no-stream` or cgroup `memory.current`; idle after 60 s warm-up, then during load |
| Cold start | From `docker start` (or process start) until the first 200 on a read endpoint, polling every ~10 ms; >= 10 repetitions; report median |
| Docker image size | `docker image ls` / `docker image inspect` for both images |
| Latency p50 / p99 and throughput | `oha`, `wrk` or `hey` on representative read and write endpoints; same concurrency and duration; warm-up excluded |
| CPU | `docker stats` during load |

```bash
docker stats --no-stream <java_container> <rust_container>
oha -z 30s -c 50 http://localhost:<port>/<read-endpoint>
docker image ls --format '{{.Repository}} {{.Size}}'
```

Use a multi-stage Dockerfile for Rust (build stage, then a slim/distroless runtime, non-root user). For the JVM, record the base image and heap flags used, since they change RSS and image size.

Apply `benchmark-checklist` before trusting results: same limiter, warm caches, enough samples, and errors counted.
