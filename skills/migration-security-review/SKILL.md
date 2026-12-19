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

A migration changes the attack surface even when features stay the same: new boundaries appear (proxy, bindings, dual auth), old protections can be lost in translation (validation, escaping, permission checks), and pipelines get new credentials. This skill reviews those migration-specific risks from a defensive point of view and gates the cutover.

This skill reviews and reports. It does not exploit systems, does not change production, and does not perform cutover steps. Findings are fixed by the maintainers of the code under review; cutover decisions belong to the user.

## Workflow

### Step 1: Scope and assets

- What is being migrated (components, languages, infrastructure, pipelines).
- Assets: user data, credentials, tokens, signing keys, payment or personal data, admin functions.
- Transition architecture: what runs at the same time (old, new, proxy, shadow path), shared databases, queues.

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
- parameterized queries / ORM safety;
- secret handling (no secrets in code, logs, images or client bundles);
- rate limiting and resource limits;
- audit logging;
- secure defaults (TLS verification, cookie flags, CORS, security headers).

Lost checks are findings even if tests pass, because tests rarely cover abuse cases.

### Step 4: Threat model the transition

For each boundary: attacker, entry point, abuse path, impact, existing control, gap, recommended mitigation. Prioritize by impact and exposure. Use a table:

| ID | Boundary | Threat / abuse path | Impact | Current control | Gap | Mitigation | Severity |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |

### Step 5: Findings and severity

Report each finding with location, evidence, impact, severity (critical, high, medium, low) and a concrete fix. Separate confirmed issues from items that could not be verified.

### Step 6: Pre-cutover security gate (mandatory)

Before production cutover, complete [references/security_gate.md](references/security_gate.md). The gate fails if any critical or high finding is open, if required checks are unverified, or if rollback and credential revocation are not prepared. Present the result to the user; cutover proceeds only with the user's approval.

## References

- [references/security_gate.md](references/security_gate.md) — mandatory pre-cutover security checklist, boundary-specific checks and gate record.
