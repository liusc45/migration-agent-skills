# Migration Examples and Templates

## Four-bucket matrix template

```markdown
| # | Source capability / component | Where (file/config) | Bucket (1 direct / 2 redesign / 3 gap / 4 target-native) | Target mapping or new design | Gap exit (hybrid / external / drop) — user decision | ADR | Verification |
| :- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| 1 | ... | ... | ... | ... | ... | ADR-00N | ... |
```

## ADR template

```markdown
## ADR-00N: <decision title>
Status: proposed | accepted (date) | superseded by ADR-00M
Bucket: 2 redesign | 3 gap | 4 target-native
Context: <source behavior and why it does not map 1:1>
Intent / contract: <observable behavior to preserve, or deliberately drop>
Options considered: <for gaps: hybrid / external / drop, with trade-offs>
Decision: <new design or chosen exit>
Consequences: <effects on users, callers, operations, and parity checks>
Decision source: explicit user decision (<quote or paraphrase of what the user chose>) | accepted plan default (Accepted recommended plan default upon plan approval — user did not separately vote on this option) | implementation decision (<technical choice made during coding or review that was not in the plan, e.g. MSRV pin, PUBLIC_BASE_URL, password-length edge policy> — not separately voted)
Approved by user: <date / reference>
```

## "What NOT to port" template (bucket 4)

```markdown
| Old code / config / infra | Why it existed in the source | Target-native capability that replaces it | Removed on purpose? (user approval) | Parity checks affected |
| :-- | :-- | :-- | :-- | :-- |
```

## Plan-validation gate checklist

- [ ] Every source capability is inventoried and classified in exactly one bucket.
- [ ] Every bucket 2 redesign has an ADR with the intent/contract.
- [ ] Every bucket 3 gap has a proposed exit and is marked pending until the user decides.
- [ ] Every bucket 4 removal is listed under "What NOT to port" and approved.
- [ ] Equivalence bar, phases with verification checks, rollback per phase, and checkpoint policy are written.
- [ ] Etapa 0 package present (detection table, metrics, cut map, data contracts).
- [ ] Static dependency graph with `[file:line]` edges and leaf-nodes-up wave order is included.
- [ ] Uncovered Edge Cases — Manual Testing Before Cutover section is included.
- [ ] JSONL stage log is emitted with no unresolved `fail`/`blocked` entries.
- [ ] The plan was presented to the user, and work stops until the user validates it.
- [ ] Approval recorded (date, plan version, scope, gap exits, checkpoint policy).

## Example 1: Python → Rust

| Source capability | Bucket | Target mapping | Gap exit | ADR |
| :-- | :-- | :-- | :-- | :-- |
| Pure functions with unit tests (parsing, pricing) | 1 direct | Rust functions; compare against recorded inputs/outputs | — | — |
| Classes with inheritance | 2 redesign | Structs + traits + composition | — | ADR-001 |
| Monkey-patching / runtime decoration of module globals | 2 redesign | Explicit configuration or trait injection | — | ADR-002 |
| Exceptions used for control flow | 2 redesign | `Result` / `Option` with explicit error types | — | ADR-003 |
| Python-only library (e.g. ML or niche SDK) with no mature crate | 3 gap | — | Hybrid: keep that part in Python via PyO3, or call a separate Python service | ADR-004 |
| Dynamic plugin loading by module name | 3 gap | — | Redesign as a registry of compiled plugins, or external plugin host; user decides | ADR-005 |
| Runtime `isinstance` checks and defensive branches | 4 target-native | Enums + exhaustive `match`; delete the checks | — | ADR-006 |
| Manual reference sharing guarded by convention | 4 target-native | Ownership/borrowing checked at compile time | — | ADR-007 |

Notes:
- Recordings of original behavior are the parity oracle for buckets 1 and 2. Bucket 4 removals must be excluded or adjusted in parity checks, with approval.
- Gaps kept hybrid keep the Python runtime for that piece; state the operational cost.

## Example 2: Jenkins → GitHub Actions

| Source capability | Bucket | Target mapping | Gap exit | ADR |
| :-- | :-- | :-- | :-- | :-- |
| Declarative `Jenkinsfile` stages | 1 direct | Workflow jobs with `needs` | — | — |
| Post-build notifications to chat | 1 direct | Notification action/step at job end | — | — |
| Scripted Groovy pipeline with shared mutable state between stages | 2 redesign | Declarative jobs passing outputs and artifacts | — | ADR-001 |
| Shared library (Groovy) used by many pipelines | 2 redesign | Reusable workflows / composite actions | — | ADR-002 |
| Long-lived agents with local caches and tools | 2 redesign | Ephemeral runners + cache/artifact actions | — | ADR-003 |
| Proprietary Jenkins plugin with no Action equivalent | 3 gap | — | Hybrid: keep that job in Jenkins and trigger it from Actions, or replace with an external tool, or drop | ADR-004 |
| Jenkins-specific approval/input steps tied to controllers | 3 gap | — | Use environments with required reviewers if equivalent; otherwise user decides | ADR-005 |
| Stored cloud credentials in Jenkins | 4 target-native | OIDC federation; delete stored secrets | — | ADR-006 |
| Hand-rolled parallel builds in Groovy | 4 target-native | `strategy.matrix`; delete loop scripts | — | ADR-007 |

Notes:
- Compare pipeline outcomes (artifacts, test results, deploy targets), not log text.
- Secrets, runners and permissions are capabilities too: inventory them.

## Example 3 (short): Monolith → services

| Source capability | Bucket | Notes |
| :-- | :-- | :-- |
| In-process function calls between modules | 2 redesign | Become network calls; define contracts, timeouts, retries. |
| Single database with cross-module joins | 3 gap | Hybrid (shared DB during transition) or split data ownership; user decides. |
| In-process transactions across modules | 3 gap | Saga/outbox redesign or keep together; user decides. |
| Built-in framework admin UI | 3 gap | Keep monolith admin (hybrid), external tool, or drop. |
| Independent scaling and deploy per service | 4 target-native | Removes monolith-wide release coordination for migrated services. |
