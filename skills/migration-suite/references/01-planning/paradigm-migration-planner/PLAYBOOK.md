---
name: paradigm-migration-planner
description: >-
  Plan migrations that are NOT 1:1, for any stack: when source and target differ
  in paradigm or semantics, some source pieces have no direct equivalent, and the
  target has capabilities the source never had. Use for requests like "plan the
  migration from X to Y", "migrate Laravel to Go/Rust", "port Python to
  Rust", "migrate Jenkins to GitHub Actions", "monolith to services", "what has no equivalent", or "what should we not
  port". Inventories capabilities, classifies each into four buckets (direct
  equivalent, idiomatic redesign, gap without equivalent, target-native gains /
  what NOT to port), writes ADRs, and stops at a mandatory plan-validation gate
  before any migration work. For backend baselines and the Challenge stage use `modernize-backend`.
---

# Paradigm Migration Planner (non-1:1 migrations, any stack)

> **Inside `migration-suite`**, contribute to the single Layer 01 plan. Return findings to the router without restarting it. Draft in chat and defer telemetry writes, ADR files, scaffolding and implementation until approval. The suite owns checkpoints and executor selection.

Use this skill when a migration crosses paradigms or semantics: languages and backends (Laravel/PHP → Go or Rust, Python → Rust, Node → Go), platforms (Heroku → Kubernetes, or CI systems such as Jenkins → GitHub Actions), architectures (monolith → services), data stores (SQL → document), or frameworks. In these migrations:

- some source pieces **translate directly**,
- some must be **redesigned** because the target expresses the same intent differently,
- some have **no equivalent** in the target,
- and the target offers **capabilities the source never had**, which make old logic unnecessary.

A line-by-line port hides these differences until late. This skill makes them explicit in a plan, and **does not migrate anything until the user validates that plan**.

## Execution contract

1. **Plan only.** This skill produces a migration plan. Do not edit source code, pipeline files, infrastructure, or configuration of the system being migrated, and do not create target scaffolding, until the user validates the plan.
2. **Inventory before classifying.** Base the plan on the real source: files, configs, plugins, jobs, dependencies, tests, and observed behavior. Mark anything not verified as "unknown — inspect X".
3. **Every capability lands in exactly one bucket** of the four-bucket matrix. No capability is left unclassified.
4. **Gaps need an explicit exit chosen by the user.** Never silently drop, stub, or fake a source behavior.
5. **Mandatory plan-validation gate.** Present the plan and **wait for the user's validation** before any migration work starts. If the user asked only for a plan, stop there.
6. **Facts vs decisions.** Find facts yourself (read code, docs, configs). Decisions about scope, behavior changes, and dropping features belong to the user.
7. **Hard gates.** Step 7 requires the Etapa 0 package and plan items 11–13.

## Workflow

Start with **Etapa 0 — Cartografía**. Reuse the router’s package in `migration-suite`. In standalone use, prepare it first using the format in Step 6.

### Step 1: Frame the migration

- Source system and target system, versions, and constraints (runtime, hosting, compliance, team skills).
- Goal of the migration and how success will be measured.
- What must keep working for users during and after the migration.

### Step 1b: Sharpen the scope (depth, not size)

Before inventorying, make the task deeper rather than bigger. Say what a top specialist in this migration would check that the request does not ask for; name the rawest evidence to start from (production logs, real data, config, schemas, traffic captures) rather than docs or summaries; name the methods and tools they would use; and name what other than you or the user would prove the result (an oracle, characterization tests, a diff against the source). Propose experiments in the plan and defer prototypes until approval. Leave preference or product choices to the user.

### Step 2: Inventory source capabilities

List every capability or component of the source, not only code: features, jobs, pipelines, plugins, integrations, configuration semantics, secrets handling, permissions, scheduling, retries, notifications, data formats, and operational behavior. For each, note where it lives (as `[file:line]` or config key; otherwise mark `unknown — inspect X`) and how it is used.

### Step 3: Research target capabilities

For each source capability, find how the target does it, from primary sources (official docs, source code). Also list **target-native capabilities** that the source does not have.

### Step 4: Classify into the four buckets

| # | Bucket | Meaning | Plan must include |
| :- | :-- | :-- | :-- |
| 1 | **Direct equivalent (1:1)** | Target has a matching construct or feature with the same contract. | Source item, target item, contract kept, check that proves parity. |
| 2 | **Idiomatic redesign (different paradigm)** | Same intent, but not a line-by-line translation. | Intent/contract in observable terms, the new target design, and an ADR. |
| 3 | **Gap without direct equivalent** | Source behavior the target does not support the same way. | One of three exits, proposed with trade-offs, **for the user to approve**: (a) keep hybrid / bridge (keep the source piece, call it from the target, FFI, sidecar, or service), (b) replace with an external service/tool, (c) deprecate or drop. |
| 4 | **Target-native gains ("what NOT to port")** | Target capabilities that did not exist in the source and absorb old logic. | Old code/config/infra to delete, and the target feature that replaces it. |

Bucket 4 items change behavior or operations on purpose: list them explicitly so later comparisons do not flag the removed behavior as a regression, and get approval.

### Step 5: Write ADRs

Write one concise **10–20 line ADR** per redesign (bucket 2), gap exit (bucket 3), or deliberate removal (bucket 4) in `DECISIONS.md` (if the repository already uses another ADR convention such as `docs/adr/`, follow the existing repo convention instead). Template in [references/migration_examples.md](references/migration_examples.md).

### Step 6: Build the plan

Open the plan with **Etapa 0 — Cartografía** (read-only, JSONL `stage: "00-cartografia"`). Use the format in `modernize-backend/references/cartografia.md`.

- **Framework detection** with version evidence from manifests, lockfiles, entry points and configuration.
- **Code-traced coupling and cut map** with fan-in and fan-out per unit, calls, shared tables, foreign keys, cycles and shared transactions per boundary. Mark gaps `unknown — measure X`. Justify cuts or show why a modular monolith is safer or cheaper.
- **Data contracts** per seam with table ownership, access paths, typed schemas, consistency, versioning and parity checks. Use internal contracts for a modular monolith.

Then include the following items.

1. Frame (Step 1) and inventory summary.
2. **Four-bucket matrix** covering every capability.
3. **ADRs** and the contracts/boundaries that must hold after migration.
4. **Equivalence bar:** what "same behavior" means for this migration (exact, normalized, or intentionally different), and how it will be checked.
5. **Gaps and proposed exits**, clearly marked as pending user decision.
6. **"What NOT to port"** list (bucket 4) with the target feature that replaces each item.
7. **Phases/waves in the dependency-graph order of item 11**, each ending with a concrete verification check. Each wave is a bracket: known-good state, one change, run the check; run it even when a tool did the edits. For compiler, transformer or engine ports, plan two phases: a pass-by-pass port that keeps the same IR and pipeline while redesigning data layout for the target (in Rust, arenas + integer indices; see `rust-go-design-patterns`), then native integration that removes the FFI/plugin serialization bridge only after parity is locked.
8. **Rollback per phase** and how to run source and target side by side if needed.
9. **Risks and unknowns**, with what would resolve each.
10. **Checkpoint policy:** by default, ask the user for go-ahead between phases; note if the user authorizes running straight through.
11. **Static dependency graph with leaf-nodes-up wave order.** Derive it from the Etapa 0 edge list without re-tracing; cite each edge `[file:line]` (imports, DI/container wiring, build manifests, table/FK ownership). Order cut units first, then modules inside each unit, topologically: leaves first; a module is ported only after its dependencies are ported or bridged by an approved gap exit. Collapse cycles into one wave or break them with an ADR-approved seam. Impact ranking decides scope; the graph decides order.
12. **Uncovered Edge Cases — Manual Testing Before Cutover:** scenario, why automation does not cover it, `[file:line]`, manual steps, expected result, owner, status. Review at minimum time zones/DST, encodings, concurrency, cron/queues, session and auth coexistence, large payloads, third-party callbacks, environment-specific config, legacy data quirks, rounding, and timeout/failure paths, plus cross-service consistency, partial failure and contract version skew for every cut or bridgeable seam. "None" must list the categories reviewed. Every row must be `passed` or user-accepted before cutover.
13. **JSONL stage log.** One JSON object per line with exactly `stage`, `file`, `line`, `error_type`, `status`, `detail` (`null` for inapplicable `file`/`line`, `error_type: "none"` on passes, `status` one of `pass|fail|fixed|blocked|skipped|manual`), ending with a summary line. Print as a fenced `jsonl` block in chat before approval; append to `migration_log.jsonl` after. Unresolved `fail`/`blocked` lines mean the stage is not complete.

### Step 7: Plan-validation gate (mandatory)

In `migration-suite`, return the draft to the router for its single approval gate. Standalone, present the plan, including the Etapa 0 package, the wave order and the edge-case list, to the user and **stop**. Ask explicitly for validation, including a decision on every bucket 3 gap exit and bucket 4 removal. Do not start migration work before the user validates. After validation, record the approval: date, approved plan version, approved scope, target, wave owners, approved gap exits and removals, and checkpoint policy. If scope, ownership, the cut map or contracts change later, update the record and ask again.

### Step 8: Handoff

After validation, hand the approved plan to the execution phase: inside `migration-suite`, return the plan to the router for one approved implementation route per wave; in standalone installs, hand off to `modernize-backend` for backend migrations to Rust or Go. Execution follows the approved buckets, ADRs, phases and checkpoints.

## Output

Present the plan and draft ADRs in chat. End with the list of decisions waiting for the user. Only after approval, save `migration_plan.md` and ADRs in the agreed location.

## References

- [references/migration_examples.md](references/migration_examples.md) — worked examples (Python → Rust, Jenkins → GitHub Actions), four-bucket matrix template, ADR template, "what NOT to port" template, and the plan-validation gate checklist.
