---
name: parity-and-shadow-testing
description: >-
  Prove that a migrated or rewritten system behaves like the original. Use when
  comparing old vs new implementations (A/B parity), capturing golden masters or
  characterization tests before changing legacy code, normalizing diffs
  (timestamps, IDs, ordering, float tolerances, volatile fields), mirroring
  production traffic to the new system (shadow traffic / dark launch), setting
  numeric exit criteria for parity, or defining automatic rollback on parity or
  error regressions. Produces a parity plan, comparison rules and a report with
  real results.
license: Apache-2.0
---

# Parity and Shadow Testing

> **Scope:** Canonical **old-vs-new behavioral equivalence gate** for every migration. Pair with `contract-testing` **only** when independent consumer teams require Pact Broker / OpenAPI Schemathesis CI gates.

A migration is correct when users and downstream systems cannot tell the difference, except for changes that were **approved on purpose**. This skill sets up the evidence: a baseline captured from the old system, comparison rules that ignore irrelevant noise without hiding real differences, shadow traffic, numeric exit criteria, and automatic rollback.

Parity thresholds and accepted behavior changes belong to the user. Propose them in the plan and get them approved before using them as a gate.

## Principles

1. **Capture before changing.** Record the old system's behavior (golden master) before porting a unit.
2. **Compare observable behavior**, not internal structure: responses, status codes, headers that matter, emitted events, database writes, files, side effects.
3. **Normalize only what is provably irrelevant.** Every ignored or normalized field is listed with a reason.
4. **Intentional differences are approved, not normalized away.** A changed behavior goes to the approved-differences list with the user's decision.
5. **Numeric criteria.** Parity is a measured rate against a threshold, not a feeling.
6. **Shadow traffic never causes side effects** in the new system toward real users or external services.
7. **Independent proof.** A reviewer that did not write the port tries to break it; a finding counts only with the command and its output. Proxies such as file times, self-reports or 'it compiles' do not count; when a check fails, suspect the observation method first.

## Workflow

### Step 1: Define the parity scope

- Select units and interfaces from the **Etapa 0 — Cartografía** cut map and data contracts (`stage: "00-cartografia"`) or their corresponding ICD entries.
- Inputs: recorded production traffic (redacted), replayed logs, generated cases, existing tests, edge cases (empty, max size, invalid, concurrent).
- Environment: pin the versions in the framework detection table for golden-master capture. Require the parity check in each seam’s data contract to pass.
- Outputs and side effects to compare: responses, DB writes, queue messages, emails/notifications (captured, not sent), files, logs that are part of the contract.
- Approved behavior changes from the migration plan or ADRs.
- Port order: take the plan's static dependency graph and capture/compare units leaf-nodes-up. If the plan has no graph, stop and request it.
- Coverage gaps: list every behavior the input set cannot exercise; each becomes a row in **Uncovered Edge Cases — Manual Testing Before Cutover**.

### Step 2: Capture golden masters / characterization tests

- Run the old system on the input set in a controlled environment and store outputs and side effects.
- Pin nondeterministic inputs where possible (clock, random seeds, external stubs).
- Store inputs and expected outputs together, versioned, so the new system replays the same cases.
- For legacy code without tests, characterization tests describe what the code does, not what it should do.

### Step 3: Define comparison and normalization rules

| Kind of difference | Typical handling | Must be documented |
| :-- | :-- | :-- |
| Timestamps, generated IDs, request IDs | Replace with placeholders or compare format only | Yes |
| Unordered collections | Sort by a stable key before comparing | Yes |
| Floating point | Absolute and/or relative tolerance (e.g. `abs(a-b) <= 1e-9`) | Yes, with the tolerance |
| Map key order, whitespace, JSON formatting | Canonical serialization | Yes |
| Headers such as `Date`, `Server` | Ignore | Yes |
| Error message wording | Compare code/status; wording only if part of the contract | Yes |
| Real behavior changes | **Not normalized**: approved-differences list | Yes, with approval |

Check relationships before masking IDs and ordering. Preserve authorization decisions, cookie attributes and observable side effects. Never add a normalization rule just to make a failing comparison pass. Investigate first.

### Step 4: Run A/B comparison

- Replay the same inputs against old and new.
- Diff normalized outputs and side effects.
- Classify each mismatch: bug in new, bug in old (record, decide with user), approved difference, nondeterminism not yet normalized, environment difference.
- Fix the new system for real bugs; rerun the full set, not only the failing case.
- Log every stage, including each comparison, in a JSONL stage log: one JSON object per line with exactly `stage`, `file`, `line`, `error_type`, `status`, `detail` (`null` for inapplicable `file`/`line`, `error_type: "none"` on passes, `status` one of `pass|fail|fixed|blocked|skipped|manual`), ending with a summary line. Use `error_type` values `parity_mismatch`, `nondeterminism`, `environment`, `approved_difference`, `uncovered_edge_case`. Before plan approval print it as a fenced `jsonl` block in chat; afterwards append to `migration_log.jsonl`.

### Corpus-first parity, runtime conformance and intentional divergence

- **Live upstream as spec.** When migrating an actively maintained system, treat the live upstream `main` (not an old release snapshot) as the behavioral spec, and re-sync the corpus when upstream changes.
- **Explicit divergence rule.** Diverge from legacy behavior only for a proven legacy bug, a crash or hang, or a target extension approved by the user. Mark every divergence in code with a comment starting `Unlike the legacy implementation,`, give the rationale, add a dedicated fixture that covers it, and list it as an approved difference.
- **Compiler / transformer / engine parity.** Prefer a shared fixture corpus with golden snapshots (e.g. `insta`, updated through the tool's review flow, never hand-edited to force a pass), paired with **before-vs-after runtime execution** of each fixture (Sprout-style), including multi-step or sequential state renders. Compare emitted output and runtime behavior of the original and compiled/transformed result; internal unit tests alone are not parity evidence.

### Legacy-DB upgrade & dirty-data gate (mandatory when a database schema changes)

A migration run that passes on a fresh database proves nothing about an existing one. Before accepting any schema migration:

- Run it twice: (a) on a **fresh/empty database**, and (b) as an **upgrade of the real legacy schema** (for example Hibernate/JPA `ddl-auto`, ORM-generated or hand-written legacy DDL, including its collations, column types and existing constraints), seeded with **dirty data**: duplicate or case-colliding active keys (`Admin` vs `admin` under a case-insensitive collation), legacy sentinel values (`0`, `-1`, empty strings, `NULL`, zero dates), oversized strings and soft-deleted rows.
- Verify expand-contract steps neither crash mid-DDL nor leave a **half-applied schema**: check the migration ledger, re-run the migration (idempotent or cleanly refused), and diff the resulting schema against the fresh-install schema.
- When dirty data blocks a new constraint (for example a unique index), the migration must detect and report the conflicting rows (or deduplicate by an approved rule) before the DDL, never fail halfway. Record both runs with command output in the JSONL log; a missing legacy-upgrade run is a failed gate.

### Step 5: Shadow traffic / dark launch

Use only when authorized and isolated. Otherwise replay synthetic fixtures and record the coverage gap. A passing aggregate rate never excuses unexplained mismatches.

- Mirror a copy of real requests to the new system; the response returned to users still comes from the old system.
- Disable or stub side effects in the shadow path: writes go to a shadow database/schema, outgoing messages to shadow topics, external calls to stubs or read-only endpoints.
- Sample if needed (e.g. 1–10 %) and include peak traffic.
- Compare responses asynchronously; store mismatches with request context (redacted).
- Watch latency and errors of the new system under real load.

### Step 6: Numeric exit criteria

Agree thresholds with the user before running. Every stage requires the graph, the updated edge-case section and a JSONL log with no unresolved `fail` or `blocked` entries. Missing or failing required checks halt advancement. Before cutover every manual case must pass or receive explicit user acceptance. These gates apply regardless of the example thresholds below. Name the one fact the cutover is safe because of and prove it with a run.

| Metric | Threshold |
| :-- | :-- |
| Match rate on golden masters | 100 % after approved differences |
| Match rate on shadow traffic | ≥ 99.9 % of compared requests |
| Unexplained mismatches | 0 |
| New-system error rate vs old | not higher than old by more than X |
| p95 / p99 latency vs old | within agreed budget |
| Shadow duration / sample size | at least N requests and M hours, including peak |
| Open manual edge cases | 0 (passed or user-accepted) |
| Unresolved `fail`/`blocked` JSONL entries | 0 |

### Performance & observability gate (before cutover)

Behavioral parity is not enough: cutover also needs production-grade performance and observability proof, measured **before** (old system) and **after** (new system) under the same load, environment and dataset.

- **Instrumentation:** the new Rust service exports traces and metrics through OpenTelemetry (`tracing` + `tracing-opentelemetry` + `opentelemetry-otlp`, W3C `traceparent` propagation); Go uses the OpenTelemetry Go SDK. Keep the telemetry backend the environment already uses. Trace context must cross the existing proxy/ingress and both stacks.
- **Load comparison:** drive the same representative scenario (not `/health`) against old and new with `oha` (e.g. `oha -z 60s -c 50 --latency-correction http://old/...` and the same for new) or `k6` (e.g. a script with `thresholds: { http_req_duration: ['p(95)<...'], http_req_failed: ['rate<...'] }`, output with `--summary-export`). Record p50/p95/p99 latency, throughput, error rate, CPU and RSS.
- **Gate:** new p95/p99 within the agreed budget versus old (or the SLO), error rate not higher than old by more than the agreed delta, and traces/metrics visible for every migrated route. Vet the measurement with `benchmark-checklist` (warm-up, repetitions, same hardware).
- **Evidence:** attach the commands and raw summaries to the parity report and log the result in the JSONL stage log (`error_type: "perf_regression"` on failures). Missing measurements are `unknown — measure X` and block cutover.

### Step 7: Automatic rollback triggers

During canary or cutover, roll back automatically (or alert for immediate manual rollback where automation is not available) when:

- parity match rate falls below the threshold over a window;
- error rate or latency exceeds the agreed budget;
- data reconciliation finds divergence.

Rollback must be rehearsed: route traffic back to the old system, disable the new path with a kill switch, and keep the old system available until the observation period ends.

### Step 8: Report

Write a parity report with: scope, input sets, normalization rules and reasons, approved differences, results per interface (counts, match rates), mismatches and their classification, shadow configuration, exit criteria vs measured values, the **Uncovered Edge Cases — Manual Testing Before Cutover** section (scenario, why automation does not cover it, `[file:line]`, manual steps, expected result, owner, status), the JSONL log path, and the recommendation (proceed, fix, or stop). Include real command output; do not claim parity without results.

## References

- [references/parity_checklist.md](references/parity_checklist.md) — checklist, normalization table, shadow safety checklist, exit criteria and rollback table templates.
