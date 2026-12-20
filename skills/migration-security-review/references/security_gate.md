# Pre-Cutover Security Gate

Complete this checklist before switching production traffic to the migrated system. Record evidence for each item (command output, config reference, test result). "Not verified" counts as not passed.

## Gate rules
- Any open **critical** or **high** finding blocks cutover.
- Any unverified required item blocks cutover unless the user explicitly accepts the risk in writing.
- Cutover itself is approved by the user.

## Boundaries
### FFI / bindings (PyO3, napi, CGO)
- [ ] `unsafe` / native glue is minimal, isolated, and documented with safety invariants.
- [ ] Panics/exceptions cannot cross the boundary unhandled.
- [ ] Buffer sizes, encodings and null values are validated at the boundary.
- [ ] Errors returned across the boundary do not leak internal details.

### Strangler proxy / front door
- [ ] Internal routes are not reachable from outside through the proxy.
- [ ] Path normalization is consistent between proxy and backends.
- [ ] Identity and forwarding headers from clients are stripped or overwritten at the edge.
- [ ] Authentication is enforced for every routed path, old and new.

### Authentication and sessions
- [ ] Old and new auth stacks agree on who is authenticated and authorized.
- [ ] Logout and revocation work across both stacks.
- [ ] Password hashes are not downgraded; legacy algorithms are migrated or rehashed on login.
- [ ] Tokens, cookies and session lifetimes match the approved policy.

### Secrets and CI/CD
- [ ] CI uses short-lived credentials (e.g. OIDC federation) where the platform supports it.
- [ ] No secrets in repository, logs, build artifacts or images.
- [ ] Third-party actions/images pinned to immutable versions or digests.
- [ ] Workflows triggered by untrusted pull requests cannot access secrets.
- [ ] Deploy credentials have least privilege.
- [ ] Old credentials are rotated or revoked after cutover (planned date recorded).

### Serialization and data
- [ ] No unsafe deserializers (e.g. pickle or native object serialization) on untrusted input.
- [ ] Schema validation rejects unexpected or malformed fields as before, or more strictly.
- [ ] Data classification and encryption in transit/at rest preserved.
- [ ] Database TLS enabled in client config/`Cargo.toml` (e.g. SQLx `tls-rustls`) and verified by build/tests when the DB requires TLS or production is targeted; a known gap left as "documented only" is an open High finding unless the user explicitly waived TLS for a local-only toy target.
- [ ] Personal data in shadow logs or comparison stores is redacted and has a retention limit.

### Permissions / RBAC
- [ ] Role and permission mapping old → new reviewed for every role.
- [ ] Default is deny where the old system denied.
- [ ] Service accounts have least privilege; no shared broad accounts introduced.

### Desktop Electron / IPC and SSH
- [ ] No encryption keys hardcoded in config, main process or renderer bundles.
- [ ] No unused ("dead") IPC channels that still allow arbitrary file read/write.
- [ ] `shell.openExternal` (and Tauri opener/shell equivalents) restricted to an allowlist of schemes and domains.
- [ ] Renderer `sandbox` is not `false`; context isolation on and `nodeIntegration` off.
- [ ] CSP is restrictive (no `unsafe-inline`/`unsafe-eval`, no wildcard sources).
- [ ] SSH host keys verified against `known_hosts` or pinned fingerprints; verification never disabled and unknown keys never accepted blindly.
- [ ] Legacy encrypted secrets/config formats migrate safely: unreadable legacy values fail closed with a clear error, never crash.

### Day-0 bootstrap, sessions and time zones
- [ ] Clean/empty database: the first privileged user can be created and can log in through a working Day-0 bootstrap path (not dead code).
- [ ] Every write command/endpoint/IPC handler enforces RBAC server-side; no discarded actor (`let _ = ...`); tested with an unauthorized role.
- [ ] Role downgrade, deactivation or deletion revokes active sessions/tokens immediately.
- [ ] Login attempts are rate-limited (bounded per account/source).
- [ ] Legacy local timestamps converted to UTC exactly once; reports and day boundaries use an explicit business time zone.

### Shadow and transition
- [ ] Shadow path cannot write to production data or call external side effects.
- [ ] Shared database writers enforce the same validation rules.

### Operations and rollback
- [ ] Security logging and alerting cover the new path.
- [ ] Rollback path tested, including reverting routing at the proxy.
- [ ] Incident contacts and procedure known.

### Rust/Axum target traps
- [ ] **`Host` / `Location` header injection:** `http::uri::Authority` accepts `userinfo@host` (e.g. `attacker@evil.com`). Reject userinfo or a malformed `Host` with `400` before any side effects, or build absolute URLs (e.g. `Location`) from an explicit `PUBLIC_BASE_URL`.
- [ ] **Secret leakage via `#[derive(Debug)]`:** never derive `Debug` on config structs holding `DATABASE_URL`, tokens or API keys; implement a custom redacted `Debug`.
- [ ] **Async runtime starvation via sync crypto:** never run synchronous BCrypt/Argon2 hashing inside `OnceLock::get_or_init` or directly on Tokio worker threads; offload it to `tokio::task::spawn_blocking` (or precompute valid static dummy hashes).

## Gate record
| Date | Scope | Open critical/high | Unverified items | Accepted risks (by user) | Gate result (pass/fail) | Approved by |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
