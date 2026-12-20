---
name: system-icd-and-rfc
description: >-
  Document system architecture for a migration or redesign with an Interface
  Control Document (ICD) and a short architecture RFC. Use when planning how
  services, the legacy system, a strangler proxy, FFI/bindings or external
  systems talk to each other; when contracts, protocols, payloads, error codes,
  versioning, timeouts or SLAs/SLOs must be written down; or when an architecture
  decision needs alternatives, failure modes, cost/latency/data impact and
  approval before implementation. Provides ICD and RFC templates and a mandatory
  approval gate.
license: Apache-2.0
---

# System ICD and Architecture RFC

Micro-design (types, function signatures, modules) is not enough for a migration. Systems also change at their **boundaries**: APIs, events, queues, database schemas shared by old and new code, proxies, FFI calls, and third-party integrations. This skill writes those boundaries down as an **ICD** and records the architecture decision as an **RFC** that the user approves before implementation.

This skill produces documents. It does not implement, deploy, or change infrastructure. The user approves the architecture as part of the migration plan.

> **Inside `migration-suite`** the router owns the single approval gate. ICD and RFC drafts are sections of that plan; Step 5 does not open a second gate.

## When to use

- A migration introduces new boundaries: strangler proxy, front door, hybrid service, PyO3/napi/CGO bindings, new service split.
- Old and new systems must interoperate during the transition (shared database, events, dual writes).
- Contracts are implicit (behavior discovered in code or logs) and must become explicit before porting.
- An architecture choice (monolith vs services, sync vs async, one database vs per-service) needs trade-offs and approval.

## Workflow

### Step 1: Map the boundaries

Use the **Etapa 0 — Cartografía** cut map. Draft one ICD entry (`IF-<n>`) per seam data contract and retain its seam ID (`S<n>`) for traceability.

1. List every interface the system exposes or consumes: HTTP/REST, gRPC, GraphQL, message queues/topics, webhooks, files/batch, database tables shared across components, CLI, FFI.
2. For each, identify producer, consumer(s), owner, and whether it changes during the migration.
3. Draw the current and target architecture with C4 context and container views (for example Mermaid C4 diagrams), marking boundaries that cross old and new code.

### Step 2: Capture the real contract

For each boundary, collect evidence: OpenAPI/proto/schema files, code, logs, recorded traffic, tests. Record observed behavior, including undocumented fields, status codes and timing. Mark anything unverified as "unknown — inspect X"; never invent a contract.

### Step 3: Write the ICD

Use the template in [references/templates.md](references/templates.md). Each interface gets:

- identity: name, version, owner, producer, consumers;
- protocol and transport: HTTP/1.1, HTTP/2, gRPC, AMQP, Kafka, files; encoding; authentication;
- request and response schemas with types, required/optional, defaults, units, formats;
- error model: error codes, payload shape, retryability;
- semantics: idempotency, ordering, delivery guarantees, pagination, partial failure. Store the Idempotency-Key atomically with the side effect; use cursor pagination for unbounded lists; keep changes additive-only within a version;
- limits: timeouts, retries and backoff, rate limits, payload size, concurrency;
- compatibility: versioning scheme, deprecation policy, which old/new combinations must work;
- SLAs/SLOs: latency percentiles, availability, throughput, data freshness;
- observability: correlation IDs, logs, metrics, traces;
- security and data classification: authn/authz, PII, encryption.

During a strangler migration, state for each interface whether the proxy forwards to old, new, or both, and how responses are compared.

### Step 4: Write the architecture RFC

Use the RFC template in [references/templates.md](references/templates.md):

1. Context and problem, with measured facts.
2. Goals and non-goals.
3. Proposed design, with diagrams and the ICD references.
4. **Alternatives evaluated and why each is rejected** (include "do nothing" and "optimize in place" when relevant).
5. Data and state: schema changes, expand-and-contract steps, dual writes, backfills, reconciliation.
6. **Failure modes and resilience**: timeouts, retries, circuit breakers, backpressure, degraded modes, partial outages.
7. **Impact**: cost, latency, capacity, data, security, operations, team.
8. Rollout and rollback plan per phase.
9. Open questions and decisions needed from the user.

### Step 5: Approval gate (mandatory)

Present the ICD and RFC and **stop**. Ask the user to approve, request changes, or reject. Record the decision: date, document versions, approved scope, and conditions. **Honest ADR attribution:** never present an accepted plan default as an explicit user choice. Each ADR decision line states its source: *explicit user decision* (quote or paraphrase what the user actually chose), *accepted plan default* ("Accepted recommended plan default upon plan approval — user did not separately vote on this option"), or *implementation decision* (a technical choice made during coding or review that was not in the plan, e.g. MSRV pin, `PUBLIC_BASE_URL`, password-length edge policy — state that it was not separately voted). Do not start implementation of the new boundaries before approval. If a contract or the design changes later, update the documents and ask again.

## Quality checklist

- [ ] Every boundary that changes during the migration has an ICD entry.
- [ ] Schemas include types, required fields, formats, units and examples.
- [ ] Error codes and retryability are defined for each interface.
- [ ] Timeouts, retries, limits and idempotency are explicit.
- [ ] Compatibility between old and new versions is stated.
- [ ] SLAs/SLOs are numeric.
- [ ] RFC lists alternatives, including doing nothing, with reasons for rejection.
- [ ] Failure modes and data migration steps are covered.
- [ ] Approval record exists before implementation.

## References

- [references/templates.md](references/templates.md) — ICD template, RFC template, approval record and a short worked example.
