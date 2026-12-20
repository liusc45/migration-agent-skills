---
name: migration-security-review
description: >-
  Defensive security review and threat modeling specific to system migrations.
  Use when a migration adds new trust boundaries: FFI/PyO3/napi/CGO bindings,
  strangler proxies or front doors that route between old and new, two
  authentication stacks running at once, secrets and OIDC in CI/CD pipelines,
  changed serialization/deserialization, permission or RBAC changes, shared
  databases during transition, or before a production cutover. Produces a threat
  model for the migration, findings with severity, and a mandatory pre-cutover
  security gate.
license: Apache-2.0
---

# Migration Security Review

> **Scope:** Canonical **pre-cutover security gate** for every migration (including transition threat modeling and password-hash verification parity). Pair with `security-audit` for deep source-first vulnerability/diff hunting or desktop/IPC/client-side/supply-chain companion reviews.

A migration changes the attack surface even when features stay the same: new boundaries appear (proxy, bindings, dual auth), old protections can be lost in translation (validation, escaping, permission checks), and pipelines get new credentials. This skill reviews those migration-specific risks from a defensive point of view and gates the cutover.

This skill reviews and reports. It does not exploit systems, does not change production, and does not perform cutover steps. Findings are fixed by the maintainers of the code under review; cutover decisions belong to the user.

## Workflow

### Step 1: Scope and assets

- What is being migrated (components, languages, infrastructure, pipelines).
- Assets: user data, credentials, tokens, signing keys, payment or personal data, admin functions.
- Transition architecture: what runs at the same time (old, new, proxy, shadow path), shared databases, queues.
- Separate runtime behavior from CI/build tooling and from tests/examples, and state out-of-scope paths. Do not claim components, flows or controls without evidence in the repo.
- Entry points to enumerate: endpoints, upload surfaces, parsers/decoders, job triggers, admin tooling, logging/error sinks. Each boundary in Step 2 must be reachable from one.

### Step 2: Trust boundaries introduced by the migration

List each new or changed boundary and who can reach it:

| Boundary | Typical risks to review |
| :-- | :-- |
| **FFI / PyO3 / napi / CGO** | Panics or exceptions crossing the boundary, memory safety in `unsafe`/C glue, lifetime and ownership of buffers, type conversions losing checks, GIL/thread assumptions, error mapping that leaks internals |
| **Strangler proxy / front door** | Path normalization differences between proxy and backends, routing rules that expose internal endpoints, header trust (`X-Forwarded-*`, identity headers) spoofable from outside, request smuggling, missing auth on internal routes |
| **Dual authentication** (old and new stacks) | Sessions or tokens accepted by one stack and not revoked by the other, weaker legacy checks kept alive, password hash migration downgrades, inconsistent authorization decisions |
| **Shadow traffic** | Copies of requests with personal data stored in logs, shadow path writing to production data, shadow endpoints reachable externally |
| **Shared database during transition** | Two writers with different validation rules, migrations granting broad privileges, backfills exposing data |
| **CI/CD** | Long-lived secrets instead of OIDC federation, secrets printed in logs, unpinned actions or images, workflows triggered by untrusted pull requests with access to secrets, deploy credentials with excessive scope |
| **Serialization / deserialization** | Switching formats or libraries (pickle, YAML, Java serialization, JSON) and losing validation; unsafe deserializers reintroduced; schema changes accepting unexpected fields |
| **Permissions / RBAC** | Roles mapped incorrectly between systems, default-allow where old was default-deny, service accounts reused with broad rights |

### Step 3: Check protections that must survive the port

For each migrated unit, confirm the new code keeps:

- input validation and output encoding;
- authentication and authorization checks on every path, including admin and internal routes;
- **password hash verification compatibility** (verify legacy PBKDF2 / bcrypt / argon2 hashes, cost parameters, and prefixes on the new stack without silent mass password resets or algorithm downgrades; rehash transparently on login only if approved);
- parameterized queries / ORM safety;
- secret handling (no secrets in code, logs, images or client bundles);
- rate limiting and resource limits;
- audit logging;
- secure defaults (TLS verification, cookie flags, CORS, security headers).

Lost checks are findings even if tests pass, because tests rarely cover abuse cases.

**Day-0 bootstrap, RBAC, sessions and time zones** (verify on the migrated system, desktop or web):

- **Day-0 fresh install:** on a clean/empty database there is a working, reachable path to create and log in the first privileged user (setup wizard, bootstrap command or documented seed). Dead or unreachable bootstrap code that leaves a new install locked out is a High finding.
- **RBAC on every write:** every write command, endpoint or IPC handler checks the caller's role; discarding the actor (for example `let _ = session`/`let _ = actor`) or checking only in the UI is a finding. Test each write with an unauthorized role.
- **Session revocation:** downgrading a role, deactivating or deleting a user immediately invalidates that user's active sessions/tokens; an old session must not keep the previous privileges.
- **Login rate limiting:** login attempts are bounded (per account and per source, with backoff or lockout) and the limit is tested.
- **Time zones:** legacy local timestamps are converted to UTC exactly once, with an explicit business time zone for reports and day boundaries (for example daily sales); compare report totals across the zone offset.

**Rust/Axum target traps** (when the target is Rust/Axum; checklist in [references/security_gate.md](references/security_gate.md)):

- **`Host` / `Location` header injection:** `http::uri::Authority` accepts `userinfo@host` (e.g. `attacker@evil.com`). Reject userinfo or a malformed `Host` with `400` before any side effects, or build absolute URLs (e.g. `Location`) from an explicit `PUBLIC_BASE_URL`.
- **Secret leakage via `#[derive(Debug)]`:** never derive `Debug` on config structs holding `DATABASE_URL`, tokens or API keys; implement a custom redacted `Debug`.
- **Async runtime starvation via sync crypto:** never run synchronous BCrypt/Argon2 hashing inside `OnceLock::get_or_init` or directly on Tokio worker threads; offload it to `tokio::task::spawn_blocking` (or precompute valid static dummy hashes).

### Step 4: Threat model the transition

For each boundary: attacker, entry point, abuse path, impact, existing control, gap, recommended mitigation. State realistic attacker capabilities from actual exposure and note non-capabilities so severity is not inflated. Prefer a few high-quality abuse paths tied to assets over a generic checklist. Rate likelihood and impact (low/medium/high) with a one-line reason, adjust for existing controls, and name the assumptions that most change the ranking. Ask the user 1-3 targeted questions about exposure, tenancy, authn/authz and data sensitivity; if unanswered, mark dependent mitigations as conditional. Mitigations name a location and control type ("enforce schema at the gateway for upload payloads", not "validate inputs"). Before finishing, confirm every entry point and every boundary appears in at least one threat. Use a table:

| ID | Boundary | Threat / abuse path | Impact | Current control | Gap | Mitigation | Severity |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |

### Step 5: Findings and severity

Report each finding with location, evidence, impact, severity (critical, high, medium, low) and a concrete fix. Separate confirmed issues from items that could not be verified.

### Step 6: Pre-cutover security gate (mandatory)

Review each wave against the approved boundaries. Record the affected contract, evidence, severity, owner and retest result. A parity match cannot waive a security failure. Before production cutover, complete [references/security_gate.md](references/security_gate.md). The gate fails if any critical or high finding is open, if required checks are unverified, or if rollback and credential revocation are not prepared. **Database TLS is never "documented only":** if the database requires TLS (for example `ssl-mode=REQUIRED` / `sslmode=require`) or a production database is targeted, enable the driver TLS feature in `Cargo.toml`/config (for SQLx, `tls-rustls` or `tls-native-tls`) and verify it builds (`cargo check`, `clippy`, `test`), or keep it as a blocking **High** finding until resolved. Only an explicit user waiver for a local-only toy target allows otherwise. Present the result to the user; cutover proceeds only with the user's approval.

## References

- [references/security_gate.md](references/security_gate.md) — mandatory pre-cutover security checklist, boundary-specific checks and gate record.
