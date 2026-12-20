# Backend Paradigm-Gap Blueprint Checklist

> **Single source of truth:** The full **four-bucket methodology, bucket definitions, exit rules, matrix template, ADR template, and worked examples** live in **`paradigm-migration-planner`** (`01-planning/paradigm-migration-planner` inside `migration-suite`). Do not duplicate that methodology here.

This reference lists only the **`modernize-backend` required blueprint contents** to verify before the Plan Validation Gate. If an item does not apply, write `"not applicable"` and why.

## Required Blueprint Contents (Stage 1, Before Plan Validation)

1. **Four-bucket matrix** produced using `paradigm-migration-planner` covering every source capability/component (bucket, target mapping, exit for gaps, ADR link).
2. **ADRs and domain contracts/boundaries:** concise 10–20 line ADRs in `DECISIONS.md` (unless the repo already uses another ADR convention such as `docs/adr/`); contracts (APIs, CLI, events, data formats) and module/domain boundaries.
3. **Numeric go/no-go thresholds set in advance:** e.g. p95 latency, RSS, RPS, cost, and parity mismatch count that count as success, hold, or stop.
4. **Equivalence bar:** what "same behavior" means (byte-for-byte or normalized, float tolerance, exit codes, error text, ordering), backed by `rust-anything obligations` or `go-anything` case manifests.
5. **Rollback and kill switches per phase:** how each phase is reverted (`rust-anything disable`, `RUST_ANYTHING_UNIT_<NAME>=original`, proxy route switch, feature flag), and numeric rollback triggers.
6. **Explicit comparison per component:** Rust vs Go vs optimize in place vs do nothing, using the Counter-Proposal template in [framework_selector.md](framework_selector.md).
7. **End state per unit** (for `rust-anything`): `replace`, `bindings`, or `scaffold`.
8. **Dependencies and cross-cutting concerns:** dependency map with target equivalents (flag missing or immature ones as Bucket 3), FFI boundaries, database/schema, auth/sessions, observability.
9. **Phased roadmap with verifiable exits:** each phase/wave ends with a concrete check (gate, replay, parity, fallback rate).
10. **Checkpoint policy between phases:** default is to **ask the user for go-ahead between phases/waves**, unless the user explicitly authorizes running straight through the approved scope.
11. **Budget:** rough time, and agent/model/token budget per phase when relevant.
12. **Approval record:** after validation, record date, approved blueprint version/commit, approved scope, approved target framework, approved Bucket 3 gap exits, Bucket 4 removals, and checkpoint policy. If scope changes later, update the record and ask again.
13. **Static dependency graph and wave order:** module graph built from static evidence with `[file:line]` per edge; waves derived leaf-nodes-up; cycles collapsed or broken with an ADR-approved seam. Impact ranking decides scope; the graph decides order.
14. **Uncovered Edge Cases — Manual Testing Before Cutover:** scenario, why automation does not cover it, `[file:line]`, manual steps, expected result, owner, status; every row `passed` or user-accepted before cutover.
15. **JSONL stage log:** one JSON object per line with `stage`, `file`, `line`, `error_type`, `status`, `detail`; printed in chat before approval, appended to `migration_log.jsonl` after; no unresolved `fail`/`blocked` entries.
