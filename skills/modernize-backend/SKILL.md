---
name: modernize-backend
description: >-
  Use when modernizing or migrating a backend or legacy codebase (Django,
  FastAPI, Node, Rails, Laravel, Spring, .NET, etc.) or when someone asks to
  'migrate to Rust': challenges the premise, measures baselines, and picks the
  best path per component (optimize in place, Rust Axum/Loco, hybrid
  strangler-fig, PyO3, Go, or do nothing) with cost model, security review, A/B
  parity, canary rollout and a go/no-go gate.
---
# Modernize a Backend: Choose the Best Stack per Component

> **Coexistence note:** If `migration-suite` is also installed in this environment, delegate to `migration-suite` as the primary orchestrator to avoid trigger conflicts.

Derived from Google's [migrate-to-rust](https://github.com/google/skills/tree/main/skills/developers/migrate-to-rust) skill (Apache-2.0). See [NOTICE](NOTICE).

Do **not** migrate everything to Rust by default. Inventory the system, measure it, **challenge the premise**, then pick a justified verdict for each component. Rust is one option, not the goal.

Act as a skeptical systems architect, performance engineer, and migration lead. Record telemetry with [`scripts/telemetry.py`](scripts/telemetry.py).

## Execution Contract

1. **Stage 0 confirmation gate.** After cloning external code and inspecting build files, present the resolved build command, run/load-test command, and working directory, and **obtain confirmation before compiling or executing cloned code**. For local code the user already asked you to run, or once confirmation is granted, proceed.
2. **Mandatory Challenge stage.** After the baseline and **before any recommendation or implementation**, complete [Stage Challenge](#stage-challenge-devils-advocate). Do not skip it because the user asked to "just migrate to Rust." Present the write-up to the user and wait if they need to decide.
3. **Measured evidence only.** Verdicts need measurements (or an explicit "unknown — measure X" that is then measured). Do not justify a rewrite with generic claims.
4. **Per-component decisions.** Use the matrix in [references/decision_matrix.md](references/decision_matrix.md). For every verdict, list the strongest counter-argument.
5. **Bounded self-heal (max 5).** On test, clippy, or A/B parity failure: log it, fix the root cause, re-test, at most **5** iterations (or 15 minutes per phase). Then record the gap instead of looping.
6. **Rust definition of done** (only for components actually rewritten in Rust): `#![forbid(unsafe_code)]` by default; the only exception is minimal, isolated `unsafe` at FFI/PyO3/napi boundary glue, with a `// SAFETY:` comment and the justification recorded in an ADR approved by the user. Also `0` `cargo clippy` warnings, unit/integration/doc/`proptest` tests with `>= 95%` branch coverage as a verifiable target that is **required for pure domain logic** (FFI glue may be exempted when justified and documented), A/B parity, and PGO/LTO when it applies (or omit cleanly if `llvm-profdata` is unavailable). This rule takes precedence over upstream guidance that allows `unsafe` more broadly.
7. **Go/no-go gate.** After parity and benchmarks, re-run Challenge with the new numbers before expanding scope or cutting over. See [Stage Go/No-Go](#stage-gono-go-re-challenge-with-results).
8. **Plan first, validated by the user.** Stage 0 (baseline), Stage Challenge and the Stage 1 blueprint/plan must be complete and **validated by the user before any code migration**: no porting, scaffolding (`rust-anything bridge`, `app front-door`), Go implementation, `enable`, or other code changes until the user approves the blueprint. Before that approval, migration tools may only be used for read-only inventory or measurement (`rust-anything worth-it` / `profile` / `analyze`, `go-anything inventory`).
9. **Orchestrator and precedence.** This skill is the **orchestrator** (layer 1). Design skills (layer 2), executor skills (layer 3) and verification skills (layer 4) plug into its stages; see [Architecture: four layers and precedence](#architecture-four-layers-and-precedence). When another bundled skill conflicts with the Plan Validation Gate, **this gate wins**.
10. **Non-1:1 migrations.** When source and target differ in paradigm, classify every source capability into the four buckets of [references/paradigm_gap_planning.md](references/paradigm_gap_planning.md) before designing code, and get the user's approval for every gap exit.

## Workflow Checklist

```markdown
- [ ] Stage 0: Acquire repo, init telemetry, check CLI prerequisites (`rust-anything --version`, `go-anything version`), confirm build/run commands, capture baseline (RSS, CPU, RPS, p50/p95/p99)
- [ ] Stage Challenge: Answer the devil's-advocate questions with evidence; work the cost model; present before recommending
- [ ] Stage 1: Audit, log opportunities and latent bugs, score the decision matrix, classify every capability in the four-bucket matrix (direct / redesign / gap / target-native), write ADRs, write the blueprint (verdict per component), including the `rust-anything analyze` / `go-anything inventory` unit map and every item in [Required blueprint contents](#required-blueprint-contents)
- [ ] Plan validation: present the blueprint to the user and **wait for approval** before any code migration
- [ ] Stage 2: Implement only the chosen and approved path(s) — optimize in place, rewrite, hybrid strangler-fig, or other; port with `rust-anything` or `go-anything` (see Tooling)
- [ ] Verification: tests + A/B parity (max 5 self-heal iterations); security review; observability parity; PGO/LTO for Rust hot paths
- [ ] Go/No-Go: re-challenge with measured results and updated payback; stop, roll back, hold hybrid, or proceed
- [ ] Cutover to production (only after Go/No-Go = proceed and user approval): shadow/canary with numeric rollback triggers, switch traffic, verify, keep the rollback path rehearsed; deploys and DNS only by the user
- [ ] Report: `modernization_report.md` and, when a Rust port was measured, `migration_infographic.html`
```

Detailed recipes: [references/challenge.md](references/challenge.md), [references/decision_matrix.md](references/decision_matrix.md), [references/stacks.md](references/stacks.md), [references/web_backend.md](references/web_backend.md), [references/security_review.md](references/security_review.md), [references/observability_rollout.md](references/observability_rollout.md), [references/cost_model.md](references/cost_model.md), [references/examples.md](references/examples.md), [references/anti_patterns.md](references/anti_patterns.md), [references/pos_checklist.md](references/pos_checklist.md), [references/pgo_and_telemetry_guide.md](references/pgo_and_telemetry_guide.md).

--------------------------------------------------------------------------------

## Stage 0: Acquisition, Confirmation & Baseline

Resolve `{codebase_path}` or `{github_url}`, detect `{legacy_language}` / framework from manifests (`pyproject.toml`, `requirements.txt`, `manage.py`, `Cargo.toml`, `go.mod`, `package.json`, `CMakeLists.txt`, …), and init telemetry:

```bash
python3 "{skill_dir}/scripts/telemetry.py" init \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --project-name "{project_name}" --legacy-lang "{legacy_language}"
python3 "{skill_dir}/scripts/telemetry.py" start-bucket \
  --telemetry "{workspace_dir}/migration_telemetry.json" --bucket discovery
python3 "{skill_dir}/scripts/telemetry.py" scan-codebase \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --phase before --dir "{legacy_src_dir}"
```

**CLI prerequisites.** Check the executors before relying on them and record the result in the baseline notes:

```bash
rust-anything --version   # expected 6.x
go-anything version       # expected 0.3.0
```

If a CLI is missing, tell the user and propose the pinned install (`npm install -g rust-anything` or `cargo install rust-anything`; `go install github.com/erwin-rs/go-anything/cmd/go-anything@v0.3.0`). Do not install software without the user's OK. If the user declines or the install fails, continue with the manual equivalents: profilers and the test suite for measurement, the project's own test suite plus a replay script of recorded inputs/outputs for parity, and say in the plan which checks are manual.

After the confirmation gate, measure the **current** system on representative load (production-like payloads, concurrency, and cache behavior — not a hello-world endpoint):

- Peak and idle RSS (MB), CPU under load
- Throughput (RPS) and latency p50 / p95 / p99
- For compute kernels: wall-clock time on deterministic seeds
- Annotate whether the limiter is app code, the database, I/O, or the network

```bash
python3 "{skill_dir}/scripts/telemetry.py" log-benchmark \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --stage legacy_baseline --label "Legacy baseline" \
  --wall-time-ms {p50_or_mean_ms} --peak-rss-mb {rss} \
  --rps {rps} --p50-ms {p50} --p95-ms {p95} --p99-ms {p99} --cpu-pct {cpu}
```

If a cheap instrumentation pass is available (slow-query log, `EXPLAIN`, N+1 detectors, profilers), capture it here. It often changes the Challenge answers. For the detected source stack, read [references/stacks.md](references/stacks.md) and try cheap, reversible optimizations first when they could change the baseline. Do not use a pre-optimization number to justify a rewrite.

--------------------------------------------------------------------------------

### Evidence-Based Architecture Diagnosis (Mandatory Before Challenge)

Never label an architecture by guess or propose an architectural rewrite by fashion. Inspect the actual codebase and cite concrete `[file:line]` / module-level evidence for:

1. **Module & directory boundaries:** What actually exists (monolith, layered MVC, Active Record, modular monolith, hexagonal, or microservices)?
2. **Dependency direction:** Do domain modules import HTTP controllers, ORMs, or framework globals, or does the domain stay isolated?
3. **Transaction & data boundaries:** Where do DB transactions start/end, and which modules share tables?
4. **Coupling hotspots & execution model:** Circular imports, god classes, synchronous cross-service RPC chains vs async queues/workers.
5. **Bottleneck proof:** Tie the observed architecture to measured baseline symptoms — if the current architecture is *not* the bottleneck, keep it.

--------------------------------------------------------------------------------

## Stage Challenge (devil's advocate)

**Mandatory. Do not recommend a rewrite, a hybrid, or even a large optimize-in-place plan until this write-up exists.** Log it (`log-challenge`) and show it to the user. Full protocol: [references/challenge.md](references/challenge.md). Watch for [references/anti_patterns.md](references/anti_patterns.md).

Answer every question. Cite a measurement or write `unknown — measure X` and go measure it.

1. **Is a migration needed at all?** What problem is actually being solved (cost, latency, reliability, hiring, compliance)? Who feels the pain today?
2. **What is the real bottleneck?** Application code, DB queries or missing indexes, N+1, connection pools, infrastructure, caching, architecture, GC/GIL, or a slow dependency? A language change will not fix a missing index.
3. **What happens if we do nothing** for 6–12 months (cost, risk, headroom)?
4. **Is the benefit worth the cost?** Include calendar time, team skills and learning curve, opportunity cost, and cutover risk. Price infra vs engineering with [references/cost_model.md](references/cost_model.md) (or `telemetry.py cost-estimate`).
5. **Are the benchmarks representative?** Peak traffic, payload size, cache hit rate, auth, and DB state should resemble production. Lab-only numbers are not enough to decide.
6. **What are the hidden costs?** Ecosystem gaps (admin, AI/ML, reporting), hiring, compile times, slower prototypes, operational unfamiliarity.
7. **Is there a cheaper fix?** Indexes, `select_related` / joins, caching, worker/process tuning (gunicorn/uvicorn), PyPy, a read replica, or extracting one hot function with PyO3/maturin.
8. **Challenge the user's premise and this skill's biases.** "Rust is always leaner" is false when the database dominates. "Keep Python" is wrong if measured RSS or tail latency is the bill and a tight service would cut it. Write down the assumption you are most likely over-weighting.
9. **For each candidate verdict, give the strongest counter-argument** (keep-and-optimize, Rust rewrite, hybrid, Go, PyO3, do nothing).
10. **Only then** propose a working hypothesis, still framed as falsifiable: what measurement would change your mind?

If Challenge concludes "do nothing" or "optimize in place first," **stop or narrow scope**. Do not start a rewrite to "see what happens."

--------------------------------------------------------------------------------

## Stage 1: Audit, Decision Matrix & Blueprint

Start the `blueprint` bucket. Audit routes, models, jobs, signals, admin, and dependencies. Log opportunities and latent bugs (`log-opportunity`). Score each component with the decision matrix (load/hot paths, RAM/CPU, team skills, library ecosystem — **AI/ML stays in Python unless measured otherwise**, risk, time, maintainability).

### Impact-Driven Prioritization (Metrics-First Scope)

Before proposing a full rewrite, score every candidate component or microservice with real metrics:

| Component / Service | Traffic (RPS) | p99 Latency | RAM / CPU Cost | Incident / Error Rate | Change Frequency | Migration Scope Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| *(cite measurement or `unknown — measure X`)* | | | | | | `surgical_hotpath` / `extract_service` / `keep_optimize` / `full_rewrite` / `leave_untouched` |

Decide explicitly **what to migrate and what to leave alone**. Prefer surgical hot-path or high-impact service extraction over big-bang rewrites unless the numbers prove otherwise.

### Pure Rust vs Equivalent Framework & Future Roadmap Gate

Do not pick a target stack just to mirror legacy code 1:1. Explicitly evaluate **upcoming features and day-2 maintenance**:
- **Pure / thin Rust (`Axum + SQLx`)** when explicit SQL, minimal abstractions, and small binary surface matter most.
- **Batteries-included equivalent (`Loco.rs`, `Tauri v2`, `GPUI`, `Dioxus`, `Slint`, `Iced`)** when the roadmap needs CRUD generators, auth, jobs, mailers, or rich UI ergonomics to ship future features fast.
- For post-migration implementation and day-2 feature conventions in Rust, follow [`rust-framework-playbooks`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/rust-framework-playbooks/SKILL.md).

Valid verdicts:

| Verdict | Typical fit |
| :------ | :---------- |
| `keep_optimize` | Working code; bottleneck is queries, cache, or process tuning |
| `rewrite_rust_axum` | Small, hot, well-bounded services (webhooks, proxies, local agents) |
| `rewrite_rust_loco` | Full backend core that needs ORM, auth, jobs, mailers (Loco + SeaORM) |
| `hybrid_strangler` | Large live system: keep the core, peel routes behind a proxy |
| `pyo3_extension` | One hot kernel inside a Python app, without leaving the ecosystem |
| `rewrite_go` | Team fluency in Go, or ops/tooling that already standardizes on it |
| `do_nothing` | Cost and risk exceed measured benefit |

Record each verdict with `log-component` (scores, justification, counter-argument). Then write the blueprint: audit, component map, target architecture, test/parity plan, benchmark plan, and phased roadmap. Web-specific work is in [references/web_backend.md](references/web_backend.md). For point-of-sale systems, also follow [references/pos_checklist.md](references/pos_checklist.md). Use [references/stacks.md](references/stacks.md) for the source stack, [references/examples.md](references/examples.md) for short worked verdicts, and [references/anti_patterns.md](references/anti_patterns.md) before locking the blueprint.

### Non-1:1 migrations: four-bucket matrix

Before designing code, classify **every** source capability or component into one of four buckets, following [references/paradigm_gap_planning.md](references/paradigm_gap_planning.md):

1. **Direct equivalent (1:1):** port contract and behavior directly.
2. **Idiomatic redesign (different paradigm):** do not translate line by line (e.g. Python monkey-patching/dynamism → Rust traits/ownership; stateful Jenkins Groovy pipelines → declarative, ephemeral GitHub Actions workflows). Extract the intent/contract and write an **ADR in `DECISIONS.md`**.
3. **Gap without direct equivalent:** propose one of three exits for the user to approve: keep hybrid/strangler (FFI/PyO3/separate service), replace with an external service/tool, or deprecate/drop.
4. **Target-native gains ("what NOT to port"):** capabilities the target has and the source lacked (e.g. OIDC, matrix builds, reusable workflows; compile-time guarantees, algebraic types, zero-copy). List the old code/infra removed because the target absorbs it.

### Required blueprint contents

The blueprint must include, or mark "not applicable" with a reason: the four-bucket matrix; ADRs plus domain contracts and boundaries; numeric go/no-go thresholds set in advance; the equivalence bar (backed by `rust-anything obligations` or `go-anything` manifests); rollback and kill switches per phase; an explicit comparison per component of Rust vs Go vs optimize vs do nothing; end state per unit (`replace` / `bindings` / `scaffold`); dependency map and FFI, database, auth and observability concerns; phased roadmap where each phase ends with a concrete check; checkpoint policy between phases (default: ask the user for go-ahead between phases/waves unless the user authorizes running straight through); budget; and, after approval, the approval record.

**Plan validation gate (mandatory).** Present the blueprint to the user — audit, component map, verdict per component with its strongest counter-argument, the four-bucket matrix and approved gap exits, ADRs, target architecture, test/parity plan, benchmark plan, phased roadmap, required blueprint contents above, and the `rust-anything analyze` / `go-anything inventory` unit map when relevant. **Do not start Stage 2 until the user validates the plan.** If the user asked for a plan only, stop after the blueprint. Otherwise continue to Stage 2 only after approval.

To design the target architecture and its blast radius before proposing it, use the pstack skills [`architect`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/architect/SKILL.md) and [`blast-radius`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/blast-radius/SKILL.md); to understand existing code first, use [`how`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/how/SKILL.md) and [`why`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/why/SKILL.md). Record design decisions as ADRs in `DECISIONS.md`.

--------------------------------------------------------------------------------

## Stage 2: Implement the Chosen Path

Start the `rewrite` bucket only for work that was actually approved **and validated by the user**. Implement **just** the agreed verdicts. Follow the approved checkpoint policy: by default, report and **ask the user for go-ahead between phases/waves** (and between units when using `rust-anything`, which already waits between units), unless the user authorized running straight through.

**Planned compatibility states are approved architecture.** A strangler proxy, the `rust-anything` front door with fallback, `hybrid_strangler`, and `scaffold` bindings are deliberate, reversible phases of the approved plan. They are not "throwaway compatibility" under the pstack principles `principle-outcome-oriented-execution` or `principle-migrate-callers-then-delete-legacy-apis`; do not remove them, or the original, before the planned lift/cutover and the user's approval.

- **keep_optimize:** indexes and query plans, caching, gunicorn/uvicorn or worker tuning, I/O and pool settings, optional PyPy. Re-measure against the same baseline.
- **hybrid_strangler:** keep the existing app on the domain core; put a proxy (Caddy, nginx, or Cloudflare) in front; move one route at a time; share the database with **backward-compatible** schema changes only; migrate sales/payments last. Details in [references/web_backend.md](references/web_backend.md).
- **Incremental Rust migration or C/C++ FFI:** the bundled Google skill [`migrate-to-rust`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/migrate-to-rust/SKILL.md) gives the staged Safe Rust workflow (audit, self-healing tests, A/B parity, PGO). Use it as an executor reference under this skill's gates; its "migrate to Rust" default never overrides the Challenge or the Plan Validation Gate.
- **rewrite_rust_axum / rewrite_rust_loco:** scaffold with `#![forbid(unsafe_code)]`, `<= 400` LOC per file target, rustdoc. Axum for small services; Loco + SeaORM for the core. Data, auth, jobs, admin, files, email, deploy, and rollback checklists are in the web reference.
- **pyo3_extension:** isolate the kernel, expose it via PyO3/maturin, keep the Python API stable, A/B the outputs. With `rust-anything`: `bridge <unit> --end-state <replace|bindings|scaffold>` → `record` → port `src/port.rs` → `build` → `diff` → `bench` → `gate` → `enable` (see [references/rust_anything.md](references/rust_anything.md)).
- **rewrite_go:** same parity, measurement, and rollback discipline as a Rust rewrite, including the **max 5** self-heal/parity iterations. With `go-anything`: case manifests, `capture` baseline/candidate, `compare`, `gate`; whole apps use `migration-app.json` and `app status` / `app gate` / `app verify` (see [references/go_anything.md](references/go_anything.md)).
- **Whole app or strangler to Rust:** `rust-anything app record` → `app front-door` → port units → `app wire` → `obligations --check` → `app lift`.

Re-benchmark after each meaningful change (`optimized_legacy`, `safe_rust`, `soa_simd`, `pgo_lto`, or a named component stage) with the same RSS / RPS / percentile fields.

### Migration governance (parity loops)

Apply these on any port, and always on PHP / Laravel / CodeIgniter -> Rust:

- **Build the parity judge first.** Before translating modules, set up a harness that drives both old and new code **only through the public surface** (HTTP, CLI, files, IPC, queue payloads) and never imports legacy internals. Confirm it passes on the original and fails on deliberately broken code; it is the exit condition for every phase.
- **Freeze the translation rulebook during execution.** Once the user approves the blueprint and its mapping rules (four-bucket matrix, ADRs, contract decisions), treat those rules as read-only while units are ported. A rule change pauses the loop, is recorded as an ADR (or blueprint revision), and is approved by the user before porting resumes; if the same failure keeps recurring, fix the rule instead of patching instances.
- **Review independently before cutover.** The agent or context that wrote a port does not sign it off. Run a separate adversarial review [`interrogate`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/interrogate/SKILL.md), parity and shadow checks [`parity-and-shadow-testing`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/parity-and-shadow-testing/SKILL.md) and the security gate [`security-audit`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/security-audit/SKILL.md) before Go/No-Go and cutover.

### Maintainable Code & Clean Documentation Standard (Mandatory)

- **Zero dead code & zero speculative wrappers:** Never ship unused helpers, single-impl traits, or boilerplate DTO/service/repository layers that add indirection without value.
- **Minimal reader load:** Keep flat domain-first modules (`<= 400` LOC/file target) with explicit data flow so any engineer opening the repo tomorrow understands it immediately.
- **Clean "why"-only docs + concise ADRs:** Public `///` docs state contracts, invariants, and error cases; inline `//` comments explain *why* (never narrate obvious syntax). Record non-obvious choices in short 10–20 line ADRs in `DECISIONS.md`.

### Verification crucible (`test_heal`, max 5)

Write unit, integration, doc, and `proptest` tests (money, taxes, and rounding must use exact decimals — never IEEE `f64` as the source of truth). Run the relevant test suite and, for Rust, `cargo clippy --all-targets`. Log every iteration with `log-test-run`. Target 0 failures, 0 clippy warnings, `>= 95%` branch coverage (required for pure domain logic; FFI glue may be exempted when justified), or document the gap.

### A/B differential parity (`parity`, max 5)

Replay the same inputs against old and new: status, JSON (ignore volatile fields), and side effects (DB rows, checksums). `rust-anything diff` / `gate` and `go-anything compare` / `gate` provide this evidence. For kernels, use `N` deterministic seeds and a documented epsilon. For HTTP APIs, also consider shadow traffic. Log `log-parity-run`. Bisect the first divergence, fix, re-run.

### PGO / LTO (`pgo_bench`, Rust only)

Follow [references/pgo_and_telemetry_guide.md](references/pgo_and_telemetry_guide.md). Re-check tests and parity on the PGO binary. If `llvm-profdata` is missing, use the documented `-Ctarget-cpu=native` + fat LTO fallback, or omit the stage cleanly.

### Security and rollout

Before cutover, complete [references/security_review.md](references/security_review.md) and [references/observability_rollout.md](references/observability_rollout.md): auth and hash compatibility, dependency audit, tracing and metrics parity, structured logs, canary or shadow traffic, feature flags, an error budget, and written rollback triggers.

--------------------------------------------------------------------------------

## Stage Go/No-Go (re-challenge with results)

**Mandatory after verification, before cutover or a wider rewrite.** Start `go_nogo`. Re-answer:

- Did RSS, RPS, or p95 move enough, on representative load, to justify the cost already spent and the cost still ahead?
- Did parity gaps, missing ecosystem pieces, or operational pain change the risk?
- Is the cheaper fix now obviously sufficient?
- Update [references/cost_model.md](references/cost_model.md) with measured instance counts and RSS. Would payback still hold?
- Are the observability and security rollback triggers numeric and rehearsed?
- Decision: **stop**, **roll back**, **hold the hybrid**, or **proceed** (with explicit rollback criteria).

Log with `log-go-nogo`. If the numbers do not support continuing, say so and stop.

--------------------------------------------------------------------------------

### pstack review

Before declaring a port done, run the pstack adversarial review [`interrogate`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/interrogate/SKILL.md) on the diff when available, check measured numbers against [`benchmark-checklist`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/benchmark-checklist/SKILL.md), and apply [`principle-prove-it-works`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/principle-prove-it-works/SKILL.md): show real output (gate results, parity diffs, benchmark numbers), not a claim that it works.

## Cutover to Production

Only after Go/No-Go decides **proceed** and the user approves the cutover. Follow [references/observability_rollout.md](references/observability_rollout.md): shadow or canary traffic, numeric rollback triggers and error budget, step up only while the budget holds, and keep the rollback path (proxy route, kill switch, previous artifact) rehearsed. Steps only the user can do (deploys, DNS, secrets, switching production traffic, retiring the original) are listed for the user; do not perform them yourself. After cutover, watch drift (e.g. `rust-anything app drift`) and record the outcome.

## Final Report

Scan implemented code (`scan-codebase --phase after`), log a spotlight where a transformation happened, write the narrative (`set-story`) honestly — including "we did not rewrite X because …" — and render:

```bash
python3 "{skill_dir}/scripts/telemetry.py" render-report \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --out "{output_dir}/modernization_report.md"
# If a Rust port was benchmarked:
python3 "{skill_dir}/scripts/telemetry.py" render-infographic \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --out "{output_dir}/migration_infographic.html" \
  --scope-summary "{what changed, and what was deliberately left alone}"
```

Give the user a short executive summary: verdicts, measured before/after, payback if infra was a driver, remaining risks, and the go/no-go outcome.

## Architecture: four layers and precedence

| Layer | Skills | Role |
| :-- | :-- | :-- |
| 1. Orchestration and decision | `modernize-backend` (this skill); [`paradigm-migration-planner`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/paradigm-migration-planner/SKILL.md) for non-1:1 planning on any stack | Measure, challenge, classify the four buckets, decide Rust vs Go vs optimize vs do nothing, write the blueprint, run the Plan Validation Gate, Go/No-Go and cutover. |
| 2. Design and architecture | [`how`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/how/SKILL.md), [`why`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/why/SKILL.md), [`architect`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/architect/SKILL.md), [`blast-radius`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/blast-radius/SKILL.md), [`c4-architecture`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/c4-architecture/SKILL.md), [`system-icd-and-rfc`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/system-icd-and-rfc/SKILL.md), [`documentation-and-adrs`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/documentation-and-adrs/SKILL.md), [`api-and-interface-design`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/api-and-interface-design/SKILL.md), [`hexagonal-architecture`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/hexagonal-architecture/SKILL.md), [`rust-go-design-patterns`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/rust-go-design-patterns/SKILL.md), [`golang-design-patterns`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/golang-design-patterns/SKILL.md), [`working-with-legacy-code`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/working-with-legacy-code/SKILL.md), plus ADRs in `DECISIONS.md` | Understand the current system, design the target and boundaries (C4, ICD, RFC with approval gate), record ADRs, choose idiomatic target patterns, and capture legacy behavior before changing it. Feeds Stage 1. |
| 3. Executors | [`rust-anything`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/rust-anything/SKILL.md), [`migrate-to-rust`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/migrate-to-rust/SKILL.md), [`go-anything`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/go-anything/SKILL.md), [`golang-modernize`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/golang-modernize/SKILL.md), [`go-modernize`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/go-modernize/SKILL.md), [`go-test-quality`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/go-test-quality/SKILL.md), [`go-ci`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/go-ci/SKILL.md), [`database-migrations`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/database-migrations/SKILL.md), [`deprecation-and-migration`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/deprecation-and-migration/SKILL.md), [`ci-cd-and-automation`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/ci-cd-and-automation/SKILL.md) | Run **only approved verdicts** in Stage 2. `golang-modernize` / `go-modernize` apply only to Go code already ported and approved. |
| 4. Verification and closure | [`benchmark-checklist`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/benchmark-checklist/SKILL.md), [`tdd`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/tdd/SKILL.md), [`interrogate`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/interrogate/SKILL.md), [`principle-prove-it-works`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/principle-prove-it-works/SKILL.md), [`parity-and-shadow-testing`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/parity-and-shadow-testing/SKILL.md), [`contract-testing`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/contract-testing/SKILL.md), [`migration-security-review`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/migration-security-review/SKILL.md), [`security-threat-model`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/security-threat-model/SKILL.md), [`security-audit`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/security-audit/SKILL.md), [`postmortem-writing`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/postmortem-writing/SKILL.md), [`self-improving-agent`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/self-improving-agent/SKILL.md), plus this skill's Go/No-Go and cutover | Prove parity and performance with real output (A/B, golden masters, shadow traffic, contracts), pass the pre-cutover security gate, then decide and cut over; record lessons and postmortems. |

**Supporting skills never override the gates.** Skills added for architecture, data, CI/CD, parity, security and learning are helpers inside their layer. They run under this skill's Plan Validation Gate and checkpoint policy: planning and review skills (for example [`system-icd-and-rfc`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/system-icd-and-rfc/SKILL.md), [`migration-security-review`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/migration-security-review/SKILL.md)) produce documents and findings for the user to approve; execution helpers ([`database-migrations`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/database-migrations/SKILL.md), [`ci-cd-and-automation`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/ci-cd-and-automation/SKILL.md), [`deprecation-and-migration`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/deprecation-and-migration/SKILL.md)) apply only to approved verdicts in Stage 2.

**Precedence.** `modernize-backend` decides *whether* and *what* to migrate; executors decide *how* to port an approved unit. The Plan Validation Gate wins over:

- pstack `principle-never-block-on-the-human` ("proceed, then present" on reversible work);
- the "Autonomy / Just do it" section of pstack `poteto-mode` (use its `playbooks/multi-phase-plan.md` instead, which hands back the plan and starts execution only on the operator's explicit go);
- `go-anything`'s instruction to "take the port through implementation, verification, and delivery" for a whole app;
- `rust-anything go`, which bridges and ports automatically.

Before approval, executors may only do read-only inventory or measurement allowed by Stage 0.

## Tooling: rust-anything, go-anything and pstack

- [references/rust_anything.md](references/rust_anything.md) — `rust-anything` CLI mapping per stage (`worth-it`, `profile`, `analyze`, `bridge`, `record`, `diff`, `bench`, `gate`, `app record`, `app front-door`, `app wire`, `obligations --check`, `app lift`). Upstream skill: [`rust-anything`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/rust-anything/SKILL.md).
- [references/go_anything.md](references/go_anything.md) — `go-anything` CLI mapping per stage (`inventory`, `migration.json`, `migration-app.json`, `capture`, `compare`, `gate`, `app *`). Upstream skill: [`go-anything`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/go-anything/SKILL.md).
- [references/paradigm_gap_planning.md](references/paradigm_gap_planning.md) — four-bucket matrix for migrations that are not 1:1.
- Supporting skills by layer (absolute links): architecture and design `c4-architecture`, `system-icd-and-rfc`, `documentation-and-adrs`, `api-and-interface-design`, `hexagonal-architecture`, `rust-go-design-patterns`, `golang-design-patterns`, `working-with-legacy-code`; execution support `database-migrations`, `deprecation-and-migration`, `ci-cd-and-automation`; verification, security and learning `parity-and-shadow-testing`, `contract-testing`, `migration-security-review`, `security-threat-model`, `security-audit`, `postmortem-writing`, `self-improving-agent`; non-1:1 planning `paradigm-migration-planner`. See [Architecture: four layers and precedence](#architecture-four-layers-and-precedence).
- pstack (when installed): `how`, `why`, `architect`, `blast-radius` for understanding and planning; `interrogate`, `benchmark-checklist` and `principle-prove-it-works` for verification. pstack never overrides the plan-validation gate.

## Bundled Resources

- [`scripts/telemetry.py`](scripts/telemetry.py) — telemetry CLI (extended from Google's script), including `cost-estimate`
- [references/challenge.md](references/challenge.md) — Challenge and go/no-go protocol
- [references/framework_selector.md](references/framework_selector.md) — concrete target framework selector and mandatory counter-proposal template (SaaS, high-throughput API/proxy, hot-path FFI vs sidecar, CLIs, data/workers, desktop apps with WebView (Tauri v2, Wails, Dioxus) or native/GPU Rust GUI (egui, iced, Slint, GPUI), plus Rust backend, data-layer, web UI, TUI, mobile shared-core, and games options).
- [references/laravel_migration.md](references/laravel_migration.md) — complete Laravel (PHP) <-> Go / Rust migration playbook (optimize in place with Octane/FrankenPHP, strangler-fig, full rewrite, and non-1:1 concept mapping).
- [references/php_to_rust_migration.md](references/php_to_rust_migration.md) — PHP -> Rust playbook for plain PHP / PHP-FPM, Symfony, Laravel, CodeIgniter 3/4 and legacy PHP: strangler-fig phases with a public-surface parity judge, paradigm traps for the four-bucket plan, Laravel and CodeIgniter target mappings.
- [references/desktop_migration.md](references/desktop_migration.md) — plan-first desktop app migration playbook (Electron -> Tauri v2 / Wails / Electron + `napi-rs`; Qt / WPF / WinForms / JavaFX / Swing / Tk -> native Rust GUI or GPUI), native GUI maturity tiers, Dioxus, Tauri v2, and GPUI deep-dives, desktop baseline metrics, WebView/IPC/OS/distribution gaps, security gate, and incremental shell swap.
- [references/decision_matrix.md](references/decision_matrix.md) — scoring and verdicts
- [references/stacks.md](references/stacks.md) — bottlenecks, cheap fixes, and targets per source stack
- [references/web_backend.md](references/web_backend.md) — ORM, auth, jobs, admin, files, email, deploy, rollback
- [references/security_review.md](references/security_review.md) — auth hashes, secrets, audits, validation, OWASP
- [references/observability_rollout.md](references/observability_rollout.md) — traces, metrics, canary, shadow, rollback triggers
- [references/cost_model.md](references/cost_model.md) — infra vs engineering cost and payback
- [references/examples.md](references/examples.md) — three short worked verdicts
- [references/anti_patterns.md](references/anti_patterns.md) — common migration mistakes
- [references/pos_checklist.md](references/pos_checklist.md) — optional point-of-sale requirements
- [references/pgo_and_telemetry_guide.md](references/pgo_and_telemetry_guide.md) — engineering standards, PGO, telemetry recipes
- [references/infographic_template.html](references/infographic_template.html) — HTML report template
- [references/rust_anything.md](references/rust_anything.md) — rust-anything integration
- [references/go_anything.md](references/go_anything.md) — go-anything integration
- [references/paradigm_gap_planning.md](references/paradigm_gap_planning.md) — non-1:1 migrations: four buckets, gap exits, ADRs, required blueprint contents
