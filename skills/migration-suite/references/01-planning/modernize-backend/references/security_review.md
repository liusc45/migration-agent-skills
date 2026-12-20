# Security Review (Before and After)

> **Delegation note:** When running inside `migration-suite`, **`04-verification-and-security/migration-security-review`** is the canonical pre-cutover security gate (including transition threat modeling and password-hash verification parity). Keep this checklist specifically for **backend OWASP specifics and hash-parameter inventory**.

Complete a security pass before recommending a cutover, and again on the
new or optimized path. This is a review checklist, not a penetration
test and not an exploit guide. A rewrite that drops auth, CORS, or rate
limits "until later" is a rollback condition.

## Before (inventory the running system)

- [ ] Catalog authentication: sessions vs tokens, cookie flags
      (`Secure`, `HttpOnly`, `SameSite`), password hash algorithm and
      parameters, MFA, reset and lockout flows.
- [ ] Confirm how existing password hashes are produced (for example
      Django PBKDF2, bcrypt, argon2, or a custom scheme). Record the
      exact algorithm, iterations, and salt format so a new stack can
      verify them.
- [ ] Map authorization: roles, object-level checks, admin bypasses,
      IDOR-prone endpoints.
- [ ] Inventory secrets: env vars, files, CI, vaults, committed `.env`
      samples. Note anything that is currently in the repo or logs.
- [ ] List dependency-audit tooling already in use (`pip-audit`,
      `npm audit`, `bundler-audit`, OWASP Dependency-Check, Snyk, and
      so on) and the last clean run.
- [ ] Record current input validation, CSRF, CORS allow-lists, rate
      limits, upload checks, and TLS termination.
- [ ] Capture a short OWASP-oriented snapshot of known gaps so the
      new system is not compared against an imagined, perfect baseline.

## After (the path that will serve traffic)

### Authentication and hash compatibility

- [ ] Existing password hashes verify on the new stack without a
      mass reset, unless Challenge explicitly accepted that cost and
      users will be notified.
- [ ] Session or JWT migration is defined (accept the old cookie and
      mint the new credential, or a visible re-login). Silent auth
      breakage is a rollback condition.
- [ ] Cookie flags, token TTL, refresh, revocation, and MFA are at
      least as strong as before.
- [ ] Password-reset, lockout, and session-fixation cases were tested,
      not only the happy login path.

### Secrets

- [ ] No secrets in the repo, container images, or structured logs.
- [ ] Production secrets come from the environment or a vault; sample
      files contain placeholders only.
- [ ] Key rotation and the difference between dev and prod credentials
      are documented.
- [ ] TLS certificates and cookie signing keys are not reused casually
      across environments.

### Dependencies

- [ ] For Rust: `cargo audit` is clean, or every advisory is waived in
      writing with an expiry. `cargo deny` (or equivalent) covers
      advisories, banned crates, license policy, and allowed sources.
- [ ] For Go, .NET, Node, or Python work, run the stack's equivalent
      audit and hold the same bar.
- [ ] Pin versions in the lockfile that is actually built in CI.
- [ ] Drop unused dependencies; do not add a crate or package "for
      later" on the hot path.

### Unsafe code and memory safety

- [ ] Rust components start with `#![forbid(unsafe_code)]`. Any later
      exception is tiny, documented, and reviewed.
- [ ] FFI (PyO3, napi-rs, CGO, JNI, P/Invoke) has a clear ownership
      boundary and is covered by tests on both sides.
- [ ] Native extensions do not re-introduce buffer or injection bugs
      the managed stack had already avoided.

### Input validation, rate limits, CORS

- [ ] Every external input is validated (types, ranges, size caps,
      encodings). Do not trust path, header, or query values for
      authorization.
- [ ] Uploads: size, content-type, and extension checks; files stored
      outside the web root or on object storage with signed URLs.
- [ ] Rate limits exist on login, reset, webhooks, and expensive
      endpoints, at least matching the old app.
- [ ] CORS is an allow-list of concrete origins, methods, and headers —
      not `*` with credentials.
- [ ] CSRF protection remains wherever cookie-based auth is used.

### OWASP pass (application level)

Walk the current OWASP Top 10 (or a short ASVS-inspired subset) against
the routes that will go live. For each item, note *reproduced in the
new stack*, *fixed*, or *accepted risk*:

- Broken access control (including IDOR and admin-only actions)
- Cryptographic failures (passwords, tokens, data at rest)
- Injection (SQL, command, template, header) — prefer parameterized
  queries / bound arguments everywhere
- Insecure design (missing abuse cases: replay, double submit)
- Security misconfiguration (debug left on, default creds, directory
  listing, overly verbose errors)
- Vulnerable and outdated components (see dependency audit)
- Identification and authentication failures
- Software and data integrity (unsigned artifacts, insecure
  deserialization, supply chain of the build)
- Security logging and monitoring failures (see
  [observability_rollout.md](observability_rollout.md))
- SSRF and unsafe outbound fetches (allow-lists, no link-local)

Payments, tax, and inventory also need the discipline in
[pos_checklist.md](pos_checklist.md) when that domain applies:
idempotency keys, exact decimals, and no double charge.

## When to stop

If hash compatibility, access control, or secret handling is worse than
the baseline and cannot be fixed inside the self-heal budget, choose
**roll back** or **hold the hybrid** at the go/no-go gate. Do not
"ship and patch auth next week."
