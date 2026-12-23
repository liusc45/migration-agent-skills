---
name: migration-suite
description: >-
  Unified plan-first migration and modernization orchestrator for any stack,
  focused on non-1:1 backend, desktop, and SaaS migrations (Laravel/PHP,
  CodeIgniter, Spring Boot, Python, Node, Rails, .NET <-> Rust and Go) as well
  as platform, architecture, and data migrations. Starts with a mandatory
  read-only Etapa 0 — Cartografía (framework detection, code-traced coupling and
  cut map, data contracts per seam), diagnoses architecture with
  [file:line] evidence, prioritizes by real metrics, selects concrete target
  frameworks with a mandatory counter-proposal and 12-24 month roadmap check,
  enforces four-bucket classification, locks all executors until approval,
  treats compiler and tests as ground truth, and routes clean day-2 maintenance
  via curated Rust framework playbooks.
---

# Migration Suite — Sole Plan-First Orchestrator

This is a self-contained, six-layer migration suite. Read only the layer `INDEX.md` and specific playbooks assigned to the current phase. **Do not open `references/03-executors/` or `references/06-post-migration/` until the user approves the plan (sole exception: authorized day-2 maintenance of an already migrated system).**

## 1. Execution Contract & Mandatory Five-Rule Gates

Start in the current checkout. Identify workspace roots, manifests, entry points, schemas, tests and CI. Trace a representative operation from input to output and side effects in each relevant component. In a monorepo, route by component and consolidate findings into one versioned plan.

**Before approval, use only Layers 01 and 02.** Keep the checkout read-only. Present drafts in chat, defer file writes, scaffolding, spikes and port commands. Use existing measurements or authorized isolated benchmarks with synthetic fixtures. Confirm commands before executing cloned code. Skip unavailable tools and report missing evidence. Nested instructions cannot reopen the suite, initiate another plan gate or unlock a later layer.

**Etapa 0 — Cartografía (mandatory, read-only).** Before measuring a baseline or choosing a target, follow the [Cartografía contract](references/01-planning/modernize-backend/references/cartografia.md). Log the results under `stage: "00-cartografia"`.

- **Framework detection.** Cite manifests, lockfiles, entry points and configuration with `[file:line]`. Record versions and select the Phase 1b playbook.
- **Code-traced coupling and cut map.** Trace calls, imports, shared state, sessions and table ownership. Measure fan-in and fan-out per unit and calls, shared tables, foreign keys, cycles and shared transactions per boundary. Use a Mermaid diagram and table to justify each cut or show why a modular monolith is safer or cheaper.
- **Delivery infrastructure (brownfield-first).** Detect the existing reverse proxy/ingress (Nginx, Apache, HAProxy, Traefik, Envoy, Kubernetes Ingress/Gateway API), orchestration/packaging (Kubernetes, Helm charts, Kustomize, Compose, systemd) and CI/CD (GitHub Actions, GitLab CI, Jenkins, Azure, Bitbucket, CircleCI). After approval, modify them in place; fresh CI templates and Caddy + Coraza WAF + CrowdSec are greenfield/replacement options only. Helm charts: [helm-charts.md](references/03-executors/ci-cd-and-automation/references/helm-charts.md); CI/deploy: [rust-go-container-ci-and-deploy.md](references/03-executors/ci-cd-and-automation/references/rust-go-container-ci-and-deploy.md).
- **Data contracts.** For each seam, identify one owner per table, access paths, typed schemas, consistency, versioning and parity checks. Use internal module contracts if the monolith stays.

1. **Rule 1 — Diagnose architecture.** Use Etapa 0 evidence to tabulate module boundaries, import direction, transaction/table ownership, coupling hotspots and sync/async execution. Cite at least two distinct `[file:line]` locations per architecture claim, always with the full repository-relative path (`[relative/path/file:line]`, never a bare file name). Mark unsupported conclusions unknown and inapplicable dimensions with reasons. Before citing any `[file:line]`, verify the exact 1-indexed line with `nl -ba <file>` (or a line-numbered reader); never count lines visually or guess offsets. Before closing any stage — and especially after any reviewer edits `src/*` — re-verify every `[file:line]` citation programmatically: the line is in range, non-empty, and not a `//`, `#` or `/*` comment line instead of the actual code. For an `a-b` range, check only that start `a` and end `b` are in range, non-empty and not comment-only (blank lines inside the range are allowed); exempt audit findings that explicitly quote a blank-line defect. **Etapa 0 citation-content gate (v6.1):** before closing Etapa 0 — in every mode, including Compact Mode on large repos — content-verify every critical `[file:line]` citation (configuration and packaging files, auth/secrets, security boundaries, entrypoints) against the exact cited line range on disk: the line must contain the symbol, key or setting the claim binds to it, not merely exist and be in range. Run `python3 <suite>/references/01-planning/modernize-backend/scripts/verify_citations.py <plan.md> --root <repo> --quiet`; fix every `CONTENT_MISMATCH`, and manually check with `nl -ba` every critical `REVIEW`/`NO_ANCHOR` item, before presenting the plan. Existence and range checks alone do not close Etapa 0. Preserve boundaries unless a measured bottleneck justifies changing them.
2. **Rule 2 — Rank by impact.** For each component report traffic, p99, CPU/RAM, incidents/errors and change frequency, with units, workload, source and time window. Substitute relevant metrics such as build duration, failed jobs, lock time or frame pacing. Rank by contribution to the same measured problem. Use `unknown — measure X` with a collection method for gaps. No `full_rewrite` when critical metrics are missing or ≤20% of components explain ≥80% of the pain. Prefer a focused change, measurement plan or no change. Never propose a full migration (e.g. to Tauri/Rust) as Option 1 without real metrics that justify it; evaluate optimizing or fixing in place first.
3. **Rule 3 — Challenge the target.** Use the [selector](references/01-planning/modernize-backend/references/framework_selector.md). Compare pure/thin Rust (plain core or Axum + SQLx) with an equivalent integrated stack (e.g. Loco.rs for SaaS). For other targets compare workload-appropriate equivalents. Include a credible counter-proposal, optimization or incremental coexistence, costs and decision reversal criteria. Test both choices against 2–3 features over 12–24 months and day-2 ownership. Label hypothetical scenarios.
4. **Rule 4 — Minimize the change.** Follow the repository’s ADR convention. If none exists, draft concise 10–20 line ADRs for `DECISIONS.md`. **Honest ADR attribution:** never present an accepted plan default as an explicit user choice. Each ADR decision line states its source: *explicit user decision* (quote or paraphrase what the user actually chose), *accepted plan default* ("Accepted recommended plan default upon plan approval — user did not separately vote on this option"), or *implementation decision* (a technical choice made during coding or review that was not in the plan, e.g. MSRV pin, `PUBLIC_BASE_URL`, password-length edge policy — state that it was not separately voted). After approval keep modules domain-first, remove dead code, justify extra abstractions, document public contracts and explain only *why* inline. Preserve approved rollback paths.
5. **Rule 5 — Compiler is ground truth (“hacer caso al compilador”).** For each Rust slice, `rustc` diagnostics through Cargo, `cargo fmt --check`, `cargo check --workspace --all-targets`, `cargo clippy --workspace --all-targets -- -D warnings` and `cargo test --workspace` override prose. Fix ownership, lifetime, type and boundary errors at the root. Never suppress diagnostics with `#[allow(...)]`, use `.unwrap()` or `.expect()` on fallible runtime paths, or add `.clone()` to dodge borrowing. Report actual commands, exit codes and output. Stop advancement on failed or unrun required checks until a successful rerun. Use native equivalents for other targets.

**One plan approval gate.** Present the Etapa 0 package first, then the evidence, ranked verdicts, comparison, matrix below, the G1 graph and wave order, the G3 section, ADR drafts, one implementation owner per wave, contract and security checks, numeric acceptance and rollback thresholds, and expand-contract steps where data changes. **Stop for explicit user approval.** **Compact Mode (automatic for small repos: <= 15 source files or <= 2 candidate units):** keep 100% of the mandatory content (Etapa 0, Rules 1–4, Stage Challenge, recommendation vs counter-proposal, G1, G2 JSONL, G3 manual tests, Plan Gate), but use concise tables and short bullets (target <= 250–350 lines / <= 20–25 KB), with no repetitive prose or restating the same finding across sections. Record date, plan version, scope, stack, the Etapa 0 verdict with each seam and data contract, owners, each Bucket 3 exit and Bucket 4 removal, and checkpoint policy (default to confirmation between waves). A user-requested Etapa 0 preview is a checkpoint inside this gate; it unlocks nothing. For plan-only requests stop here. Reopen approval if scope, owner, cut map or contracts change.

**Three hard stage-completion gates (not suggestions).** A stage, wave or plan missing any of these is incomplete and blocks the next gate. No nested playbook may waive them.

- **G1 — Static dependency graph (leaf-nodes-up).** Before any code is ported, derive the module dependency graph from the Etapa 0 edge list (the single traced source: imports/`use`/`require`, autoload and DI wiring, build manifests, calls, table/FK ownership, each edge `[file:line]`); never re-trace it. Order cut units topologically over cross-seam edges, then modules inside each unit: leaves (no in-scope dependencies) first; a module is ported only after its dependencies are ported or bridged by an approved gap exit. Collapse cycles into one wave or break them with an ADR-approved seam. Impact ranking decides scope; the graph decides order.
- **G2 — JSONL stage log.** Every stage, starting with `stage: "00-cartografia"`, emits one JSON object per line with exactly `stage`, `file`, `line`, `error_type`, `status`, `detail` — `null` for inapplicable `file`/`line`, `error_type: "none"` on passes, `status` one of `pass|fail|fixed|blocked|skipped|manual` — and ends with a summary line. Before plan approval print it as a fenced `jsonl` block in chat; after approval append to `migration_log.jsonl`. No log, or unresolved `fail`/`blocked` lines, means the stage is not complete.
- **G3 — Uncovered Edge Cases — Manual Testing Before Cutover.** The plan includes this section: scenario, why automation does not cover it, `[file:line]`, manual steps, expected result, owner, status. Review at minimum time zones/DST, encodings, concurrency, cron/queues, session and auth coexistence, large payloads, third-party callbacks, environment-specific config, legacy data quirks, rounding, and timeout/failure paths, plus cross-service consistency, partial failure and contract version skew for every cut or bridgeable seam. "None" must list the categories reviewed. Every row must be `passed` or explicitly accepted by the user before cutover.

## 2. Non-1:1 Four-Bucket Matrix (Summary)

Full methodology, templates, and ADR workflow live solely in [paradigm-migration-planner](references/01-planning/paradigm-migration-planner/PLAYBOOK.md):

| Bucket | Meaning | Required Action |
| --- | --- | --- |
| **1. Direct equivalent** | Source capability maps 1:1 to target | Port faithfully and lock with parity tests. |
| **2. Idiomatic redesign** | Same intent, different target paradigm | Redesign idiomatically; record a concise ADR. |
| **3. Gap without equivalent** | No direct drop-in in target | **Never drop or stub silently.** User picks exit (hybrid, external, drop). |
| **4. Target-native gain** | Target makes old source code unnecessary | List under **"What NOT to port"** for user confirmation. |

## 3. Mutually Exclusive Orchestration Routing Table

Open **only** the playbooks matching the current phase and source stack. No two playbooks own the same step.

| Phase | Allowed Layers | Trigger / Stack | Open ONLY These Playbooks | Mandatory Exit Gate |
| --- | --- | --- | --- | --- |
| **Etapa 0 — Cartografía** *(read-only, mandatory)* | `01-planning` | Any codebase | [cartografia.md](references/01-planning/modernize-backend/references/cartografia.md) | Framework detection table + coupling metrics + cut map (or modular-monolith proof) + data contracts + `00-cartografia` JSONL. |
| **1. Inspect & Diagnose** *(read-only)* | `01-planning` | Any codebase (use only applicable baseline and Challenge sections) | [modernize-backend](references/01-planning/modernize-backend/PLAYBOOK.md) (baseline, Diagnosis from Etapa 0 evidence, Impact-Driven Prioritization, Challenge, Cost Model) | Measured baseline (or `unknown — measure X`) + 5-dimension `[file:line]` table + metrics table + Challenge write-up. |
| **1b. Stack Planning** *(read-only)* | `01-planning` | Spring Boot (Java) -> Rust | [spring-boot-to-rust](references/01-planning/spring-boot-to-rust/PLAYBOOK.md) | Version matrix + HTTP contract incl. parity bugs + `modern-java-baseline` counter-proposal. |
| **1b. Stack Planning** *(read-only)* | `01-planning` | CodeIgniter 3 or 4 -> Rust | [codeigniter-to-rust](references/01-planning/codeigniter-to-rust/PLAYBOOK.md) *(do NOT open `php_to_rust_migration.md`)* | Exact CI3 vs CI4 detection + public-surface parity judge spec. |
| **1b. Stack Planning** *(read-only)* | `01-planning` | Laravel -> Go or Rust, plain PHP / Symfony -> Rust | [laravel_migration.md](references/01-planning/modernize-backend/references/laravel_migration.md) (Laravel) and [php_to_rust_migration.md](references/01-planning/modernize-backend/references/php_to_rust_migration.md) §1–2 (plain PHP/Symfony) or §3 (Laravel -> Rust only) | Optimize-in-place (Octane/FrankenPHP) vs strangler vs rewrite compared. |
| **1b. Stack Planning** *(read-only)* | `01-planning` | VB6 / VBA / VB.NET WinForms + MS Access / SQL Server (T-SQL) | [vb_microsoft_db_migration.md](references/01-planning/modernize-backend/references/vb_microsoft_db_migration.md) *(plus desktop_migration.md for desktop shell targets)* | Project/COM/OCX inventory + Access/T-SQL schema & drift audit + VB semantics & legacy security gaps + .NET in-place counter-proposal. |
| **1b. Stack Planning** *(read-only)* | `01-planning` | Desktop (Electron/Qt/WPF/JavaFX/Tk) | [desktop_migration.md](references/01-planning/modernize-backend/references/desktop_migration.md) | Per-OS baseline (cold start, RSS, bundle, frame pacing, idle wakeups) + WebView/IPC/OS gaps. |
| **1b. Stack Planning** *(read-only)* | `01-planning` | Non-backend (CI, infra, DB, architecture) | [paradigm-migration-planner](references/01-planning/paradigm-migration-planner/PLAYBOOK.md) (reuse this matrix in phase 2) | Capability inventory + 4-Bucket Matrix. |
| **2. Decide, Design & Plan Gate** *(read-only)* | `01-planning` + `02-architecture-and-data` | All migrations | [framework_selector.md](references/01-planning/modernize-backend/references/framework_selector.md) + [paradigm-migration-planner](references/01-planning/paradigm-migration-planner/PLAYBOOK.md) + only needed `02` playbooks: `system-icd-and-rfc` *(drafts ICD entries from seam data contracts)*, `database-migrations`, `rust-go-design-patterns`, `working-with-legacy-code` | **HARD USER GATE:** Deliver the Etapa 0 package, Rules 1–4 artifacts, the G1 graph and wave order, the G3 section, the G2 log and the Rule 5 verification plan and **STOP**. Record approval before unlocking Layers 03 and 06. |

For other stacks use the common diagnosis and planner directly. Reuse specialist findings in the same plan. If no change is justified, report the evidence and stop. The Etapa 0 framework detection table selects the 1b row.

### Phase 3 — One owner per approved wave

After approval, use Layer 04 to build the public-contract comparison first. Check it against the original and a deliberately failing fixture. Select exactly one implementation route by the approved deliverable. Split mixed work into separate waves. Never start a second executor to fix a failing first one.

| Deliverable | Owner |
| --- | --- |
| Recorded unit or app port with a supported bridge, replay and diff workflow | Layer 03 [rust-anything](references/03-executors/rust-anything/PLAYBOOK.md) |
| Staged Safe Rust conversion needing a custom boundary, e.g. C/C++ FFI outside that bridge workflow | Layer 03 [migrate-to-rust](references/03-executors/migrate-to-rust/PLAYBOOK.md) |
| Framework-native redesign against an approved contract, without a port workflow | Layer 06 [rust-framework-playbooks](references/06-post-migration/rust-framework-playbooks/PLAYBOOK.md) directly. Skip both Layer 03 Rust porters. |
| Go port, existing Go upgrade, or Go pipeline | Layer 03 `go-anything`, `go-modernize`, or `go-ci` respectively. Use `go-test-quality` for test guidance. |
| Non-Go pipeline | Layer 03 `ci-cd-and-automation` |
| Other stacks, data changes, in-place fixes or unsupported tooling | Approved repository-native procedure with explicit commands and rollback. Never force a language port. |

All Rust routes share the [maintainability audit](references/06-post-migration/rust-framework-playbooks/references/maintainable-rust.md) as a checklist. For Go run `go build ./...`, `go vet ./...`, `golangci-lint run`, `go test -race -shuffle=on ./...` and the selected porter's gate where applicable.

### Phase 4 — Verify every wave and decide

Layer 04 [parity-and-shadow-testing](references/04-verification-and-security/parity-and-shadow-testing/PLAYBOOK.md) owns old/new behavior and side effects. [migration-security-review](references/04-verification-and-security/migration-security-review/PLAYBOOK.md) owns transition security. Add `contract-testing` for independent consumers, `security-audit` for deeper reviews or desktop IPC, and the parity playbook's independent adversarial pass.

Use `benchmark-checklist` to validate performance measurements. Require the before/after performance & observability gate (OpenTelemetry traces/metrics plus `oha` or `k6` p50/p95/p99 and error rate, old vs new under the same load). Recheck each cut seam's callers and shared tables against the Etapa 0 cut map, run each data contract's parity check, compare benchmarks, actual command output and rehearsed rollback. Require zero unexplained differences, zero open Critical/High findings and all approved thresholds met, a G2 log with no unresolved `fail`/`blocked` line, and every G3 row `passed` or user-accepted. Reassess the original case using measured results. Hold or roll back on failure. **Cutover requires separate user sign-off.** Leave deployment, DNS and production traffic changes to the user. After sign-off use Layer 02 `deprecation-and-migration` to retire the legacy side and migrate remaining callers.

### Day 2 — Maintain the approved system

Deliver one post-migration report (`modernization_report.md`) with contracts, accepted differences, measured results, JSONL log path, cutover outcome, rollback instructions and remaining risks. Include the full G3 **Uncovered Edge Cases — Manual Testing Before Cutover** section with final results or explicit user acceptances, even if only reviewed categories remain.

For an already migrated Rust system with an established target and authorized maintenance scope, enter Layer 06 directly. Add one tested vertical slice, repeat Rules 4–5 and rerun affected Layer 04 checks. Use native maintenance workflows elsewhere. Use Layer 05 `postmortem-writing` for incidents and rollbacks, and `correct` for recurring mistakes. A new migration decision returns to planning.

## 4. Six-Layer Progressive Index

Open a layer's `INDEX.md` to pick only the playbooks needed for the active phase:

1. **Planning & Challenge:** [references/01-planning/INDEX.md](references/01-planning/INDEX.md)
2. **Architecture, Interfaces & Data:** [references/02-architecture-and-data/INDEX.md](references/02-architecture-and-data/INDEX.md)
3. **Executors *(LOCKED until plan approval)*:** [references/03-executors/INDEX.md](references/03-executors/INDEX.md)
4. **Verification, Parity & Security:** [references/04-verification-and-security/INDEX.md](references/04-verification-and-security/INDEX.md)
5. **Learning & Postmortems:** [references/05-learning-and-principles/INDEX.md](references/05-learning-and-principles/INDEX.md)
6. **Post-Migration Implementation & Day-2 Maintenance:** [references/06-post-migration/INDEX.md](references/06-post-migration/INDEX.md)

## 5. Precedence Rules (Conflict Resolution)

When a bundled playbook conflicts with this orchestrator, **this `SKILL.md` wins**:

| Bundled Playbook / Topic | Potential Conflict | Rule in `migration-suite` |
| --- | --- | --- |
| `modernize-backend` | Describes itself as top-level orchestrator when standalone | **Deferred here.** `migration-suite` is the sole 6-layer orchestrator. |
| `go-anything` / `rust-anything` | Auto-porting or implementation commands (`go`, `bridge`) | **Keep Layer 03 closed until approval.** Only read-only CLI inventory or authorized measurement is permitted during planning. |
| `migrate-to-rust` | Broader `unsafe` allowance or Rust-by-default framing | Challenge premise first; `#![forbid(unsafe_code)]` default (isolated FFI glue + `// SAFETY:` + ADR only). |
| Layered boilerplate (ports/adapters, `dto/services/repositories`) | Prescribes extra layers by default | **Minimal-surface flat domain modules (`maintainable-rust.md`) win** unless Diagnosis + ADR justify extra layers. |
| `correct` / bundled autonomy rules | Autonomy rules overriding human checkpoints | **Never bypass the Plan Gate** or silently decide Bucket 3/4 exits. |
| `system-icd-and-rfc` | Has its own mandatory approval step | **Folded into the single plan gate.** ICD/RFC drafts are plan sections. |
| "Stage 0" in `modernize-backend` | Collides with Etapa 0 — Cartografía | **Stage 0 means Acquisition, Confirmation & Baseline.** Run Cartografía once the checkout is available, before confirmation and baseline measurement. |

Attribution and licenses for all bundled playbooks are in [NOTICE.md](NOTICE.md) and [licenses/](licenses/).
