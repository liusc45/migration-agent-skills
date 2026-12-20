# Planning Migrations That Are Not 1:1 (Paradigm-Gap Planning)

Many migrations are **not** line-by-line translations. The source and target differ in paradigm, so some source pieces have **no direct equivalent**, and the target offers **capabilities the source never had**. Examples: Python → Rust (dynamic monkey-patching, duck typing and runtime reflection versus ownership, traits and compile-time types), or Jenkins → GitHub Actions (stateful Groovy pipelines and long-lived agents versus declarative workflows, ephemeral runners, OIDC and reusable workflows).

Do not force a 1:1 port in these cases. **Plan the gap explicitly**, and let the user approve how each gap is closed before any code is migrated.

For non-1:1 migration planning on any stack (not only backends), see the standalone skill [`paradigm-migration-planner`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/paradigm-migration-planner/SKILL.md).

## The four buckets (mandatory, before designing code)

Classify **every** capability or component of the source system into exactly one bucket. Use the inventory from Stage 0/1 (`rust-anything analyze` / `obligations`, `go-anything inventory`, manifests, CI files, plugin lists).

| # | Bucket | What it means | What the plan must contain |
| :- | :-- | :-- | :-- |
| 1 | **Direct equivalent (1:1)** | The target has a matching construct, library or feature with the same contract. | Source item, target item, contract kept, parity check that proves it. |
| 2 | **Idiomatic redesign (different paradigm)** | Behavior can be reproduced, but not by translating line by line. Extract the **intent/contract**, design the target-native way. | Intent/contract in observable terms, the new design, and an **ADR in `DECISIONS.md`** explaining why and what changes for callers. |
| 3 | **Gap without direct equivalent** | Something the source does that the target does not support the same way (library without a mature crate/module, proprietary plugin, runtime feature). | One of the **three explicit exits** below, with trade-offs, **for the user to approve**. |
| 4 | **Target-native gains ("what NOT to port")** | Capabilities that did not exist in the source and make old logic or infra unnecessary. | List of old code/infra/config that is **deleted or absorbed** by the target, and the target feature that replaces it. |

### Bucket 2 examples

- Python monkey-patching, dynamic dispatch or runtime decorators → Rust traits, enums, generics, or explicit composition. Record the observable contract (inputs, outputs, errors, ordering) and redesign.
- Jenkins scripted/Groovy pipelines with shared mutable state → GitHub Actions declarative workflows with job outputs and artifacts. Record what the pipeline guarantees (order, retries, artifacts), then redesign.

### Bucket 3: the three explicit exits (user chooses)

For every gap, propose one exit and ask the user to approve it. Never pick silently.

1. **Keep hybrid / strangler:** leave the piece in the source and reach it through FFI, PyO3, napi-rs, a sidecar, or a separate service. For `rust-anything` units this is usually end state `bindings`.
2. **Replace with an external service or tool:** use a maintained third-party or managed alternative; record license, cost and operational impact.
3. **Deprecate or drop:** remove the behavior on purpose; record who is affected and the migration path for users.

### Bucket 4 examples

- GitHub Actions: OIDC federation (removes stored cloud credentials), matrix builds (removes hand-rolled parallel jobs), reusable workflows and composite actions (removes shared-library Groovy code), environments with approvals.
- Rust: compile-time guarantees, algebraic data types and exhaustive matching (removes runtime type checks and defensive branches), ownership (removes manual locking discipline in some designs), zero-copy parsing.

Dropping old logic is a behavior decision: list it in the plan and get approval, because parity checks against the old system will otherwise flag the removed behavior as a difference.

## Required blueprint contents (Stage 1, before asking for validation)

The blueprint presented for validation **must** include all of the following. If an item does not apply, write "not applicable" and why.

1. **Four-bucket matrix** covering every source capability/component (bucket, target mapping, exit for gaps, ADR link).
2. **ADRs and domain contracts/boundaries:** one ADR per redesign or gap decision in `DECISIONS.md`; contracts (APIs, CLI, events, data formats) and module/domain boundaries.
3. **Numeric go/no-go thresholds set in advance:** e.g. p95 latency, RSS, RPS, cost, and parity mismatch count that count as success, hold, or stop.
4. **Equivalence bar:** what "same behavior" means (byte-for-byte or normalized, float tolerance, exit codes, error text, ordering), backed by the `rust-anything obligations` inventory or the `go-anything` case manifests.
5. **Rollback and kill switches per phase:** how each phase is reverted (`rust-anything disable`, `RUST_ANYTHING_UNIT_<NAME>=original`, proxy route switch, feature flag), and the numeric rollback triggers.
6. **Explicit comparison per component:** Rust vs Go vs optimize in place vs do nothing, each with its strongest counter-argument.
7. **End state per unit** (for `rust-anything`): `replace`, `bindings`, or `scaffold`.
8. **Dependencies and cross-cutting concerns:** dependency map with target equivalents (flag missing or immature ones as bucket 3), FFI boundaries, database/schema, auth/sessions, observability.
9. **Phased roadmap with verifiable exits:** each phase/wave ends with a concrete check (gate, replay, parity, fallback rate).
10. **Checkpoint policy between phases:** default is to **ask the user for go-ahead between phases/waves**, unless the user explicitly authorizes running straight through the approved scope.
11. **Budget:** rough time, and agent/model/token budget per phase when relevant.
12. **Approval record:** after validation, record date, approved blueprint version/commit, approved scope, approved gap exits, and checkpoint policy. If scope changes later, update the record and ask again.

## Matrix template

```markdown
| Source capability / component | Bucket (1 direct / 2 redesign / 3 gap / 4 target-native) | Target mapping or design | Gap exit (hybrid / external / drop) | ADR | Parity / check |
| :-- | :-- | :-- | :-- | :-- | :-- |
| ... | ... | ... | ... | ADR-00N | ... |
```

## ADR template

```markdown
## ADR-00N: <decision title>
Status: proposed | accepted (date) | superseded by ADR-00M
Bucket: 2 redesign | 3 gap | 4 target-native
Context: <source behavior and why it does not map 1:1>
Intent / contract: <observable behavior that must be preserved, or deliberately dropped>
Decision: <new design, or chosen gap exit>
Consequences: <what callers, ops, and parity checks must account for>
Approved by user: <date / reference>
```

## Worked sketch: Jenkins → GitHub Actions

| Source capability | Bucket | Target mapping | Gap exit | ADR |
| :-- | :-- | :-- | :-- | :-- |
| Declarative `Jenkinsfile` stages | 1 direct | Workflow `jobs` with `needs` | — | — |
| Scripted Groovy pipeline with shared state | 2 redesign | Declarative jobs + job outputs/artifacts | — | ADR-001 |
| Proprietary Jenkins plugin with no Action | 3 gap | — | hybrid (keep Jenkins job via `workflow_dispatch` trigger) or external replacement | ADR-002 |
| Static cloud credentials in Jenkins | 4 target-native | OIDC federation; delete stored secrets | — | ADR-003 |
| Hand-built parallel builds | 4 target-native | `strategy.matrix`; delete loop scripts | — | ADR-004 |

## Worked sketch: Python → Rust

| Source capability | Bucket | Target mapping | Gap exit | ADR |
| :-- | :-- | :-- | :-- | :-- |
| Pure functions with tests | 1 direct | Rust functions + recorded cases (`rust-anything record`) | — | — |
| Monkey-patched module globals | 2 redesign | Explicit config/trait injection | — | ADR-001 |
| Python-only ML library | 3 gap | — | hybrid via PyO3 (keep Python) | ADR-002 |
| Runtime `isinstance` checks everywhere | 4 target-native | Enums + exhaustive `match` | — | ADR-003 |
