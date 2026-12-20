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
  before any migration work.
---

# Paradigm Migration Planner (non-1:1 migrations, any stack)

> **Coexistence note:** If `migration-suite` is also installed in this environment, delegate to `migration-suite` as the primary orchestrator to avoid trigger conflicts.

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

## Workflow

### Step 1: Frame the migration

- Source system and target system, versions, and constraints (runtime, hosting, compliance, team skills).
- Goal of the migration and how success will be measured.
- What must keep working for users during and after the migration.

### Step 2: Inventory source capabilities

List every capability or component of the source, not only code: features, jobs, pipelines, plugins, integrations, configuration semantics, secrets handling, permissions, scheduling, retries, notifications, data formats, and operational behavior. For each, note where it lives (file/line or config) and how it is used.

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

Write one ADR per redesign (bucket 2), gap exit (bucket 3), or deliberate removal (bucket 4) in `DECISIONS.md`. Template in [references/migration_examples.md](references/migration_examples.md).

### Step 6: Build the plan

The plan must contain:

1. Frame (Step 1) and inventory summary.
2. **Four-bucket matrix** covering every capability.
3. **ADRs** and the contracts/boundaries that must hold after migration.
4. **Equivalence bar:** what "same behavior" means for this migration (exact, normalized, or intentionally different), and how it will be checked.
5. **Gaps and proposed exits**, clearly marked as pending user decision.
6. **"What NOT to port"** list (bucket 4) with the target feature that replaces each item.
7. **Phases/waves**, each ending with a concrete verification check, and the order that keeps the system working.
8. **Rollback per phase** and how to run source and target side by side if needed.
9. **Risks and unknowns**, with what would resolve each.
10. **Checkpoint policy:** by default, ask the user for go-ahead between phases; note if the user authorizes running straight through.

### Step 7: Plan-validation gate (mandatory)

Present the plan to the user and **stop**. Ask explicitly for validation, including a decision on every bucket 3 gap exit and bucket 4 removal. Do not start migration work before the user validates. After validation, record the approval: date, approved plan version, approved scope, approved gap exits, and checkpoint policy. If scope changes later, update the record and ask again.

### Step 8: Handoff

After validation, hand the approved plan to the execution workflow for that stack (for backend migrations to Rust or Go, the `modernize-backend` skill orchestrates execution and verification). Execution follows the approved buckets, ADRs, phases and checkpoints.

## Output

Write the plan as `migration_plan.md` (and ADRs in `DECISIONS.md`) in a location the user chooses, or present it in chat if the user prefers. End with the list of decisions waiting for the user.

## References

- [references/migration_examples.md](references/migration_examples.md) — worked examples (Python → Rust, Jenkins → GitHub Actions), four-bucket matrix template, ADR template, "what NOT to port" template, and the plan-validation gate checklist.
