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

> **Inside `migration-suite`**, contribute to the single Layer 01 plan. Return findings to the router without restarting it. Draft in chat and defer telemetry writes, ADR files, scaffolding and implementation until approval. The suite owns checkpoints and executor selection.

Derived from Google's [migrate-to-rust](https://github.com/google/skills/tree/main/skills/developers/migrate-to-rust) skill (Apache-2.0). See [NOTICE](NOTICE).

Do **not** migrate everything to Rust by default. Inventory the system, measure it, **challenge the premise**, then pick a justified verdict for each component. Rust is one option, not the goal.

Act as a skeptical systems architect, performance engineer, and migration lead. Record telemetry with [`scripts/telemetry.py`](scripts/telemetry.py).

## Execution Contract

1. **Stage 0 confirmation gate.** After cloning external code and inspecting build files, present the resolved build command, run/load-test command, and working directory, and **obtain confirmation before compiling or executing cloned code**. For local code the user already asked you to run, or once confirmation is granted, proceed.
2. **Mandatory Challenge stage.** After the baseline and **before any recommendation or implementation**, complete [Stage Challenge](#stage-challenge-devils-advocate). Do not skip it because the user asked to "just migrate to Rust." Present the write-up to the user and wait if they need to decide.
3. **Measured evidence only.** Verdicts need measurements (or an explicit "unknown — measure X" that is then measured). Do not justify a rewrite with generic claims.
4. **Per-component decisions.** Use the matrix in [references/decision_matrix.md](references/decision_matrix.md). For every verdict, list the strongest counter-argument.
5. **Bounded self-heal (max 5).** On test, clippy, or A/B parity failure: log it, fix the root cause, re-test, at most **5** iterations (or 15 minutes per phase). Then stop, log the gap as `blocked`, and return to the user; an unresolved failure never counts as done. When two fixes sharing one premise fail the same gate, write the premise down and test it before a third fix. A guard is a fix only when the state it handles is legitimate; fix the pattern, not the instance.
6. **Rust definition of done** (only for components actually rewritten in Rust): `#![forbid(unsafe_code)]` by default; the only exception is minimal, isolated `unsafe` at FFI/PyO3/napi boundary glue, with a `// SAFETY:` comment and the justification recorded in an ADR approved by the user. Also `0` `cargo clippy` warnings, unit/integration/doc/`proptest` tests with `>= 95%` branch coverage as a verifiable target that is **required for pure domain logic** (FFI glue may be exempted when justified and documented), A/B parity, and PGO/LTO when it applies (or omit cleanly if `llvm-profdata` is unavailable). This rule takes precedence over upstream guidance that allows `unsafe` more broadly.
7. **Go/no-go gate.** After parity and benchmarks, re-run Challenge with the new numbers before expanding scope or cutting over. See [Stage Go/No-Go](#stage-gono-go-re-challenge-with-results).
8. **Plan first, validated by the user.** Etapa 0 — Cartografía, Stage 0 (baseline), Stage Challenge and the Stage 1 blueprint/plan must be complete and **validated by the user before any code migration**: no porting, scaffolding (`rust-anything bridge`, `app front-door`), Go implementation, `enable`, or other code changes until the user approves the blueprint. Before that approval, migration tools may only be used for read-only inventory or measurement (`rust-anything worth-it` / `profile` / `analyze`, `go-anything inventory`).
9. **Role and precedence.** When bundled inside `migration-suite`, **`migration-suite` is the sole 6-layer orchestrator** and this skill serves as the Layer 01 backend/desktop planning, baseline, Challenge, and Go/No-Go playbook. In standalone installs, follow this skill directly and use its Plan Validation Gate as the controlling gate over any helper skill.
10. **Non-1:1 migrations.** When source and target differ in paradigm, classify every source capability into the four buckets defined canonically in `paradigm-migration-planner` before designing code, and get the user's approval for every gap exit.

## Hard Stage-Completion Gates (mandatory — a missing item blocks the gate)

1. **Static dependency graph (leaf-nodes-up).** Before any code is ported, derive the module dependency graph from the Etapa 0 — Cartografía edge list ([references/cartografia.md](references/cartografia.md)); never re-trace it. Cite each edge `[file:line]` (imports, DI/container wiring, build manifests, table/FK ownership). Order cut units first, then modules inside each unit, topologically: leaves (no in-scope dependencies) first; a module is ported only after its dependencies are ported or bridged by an approved gap exit. Collapse cycles into one wave or break them with an ADR-approved seam. Impact ranking decides scope; the graph decides order. A hot module with unported dependencies either pulls them into earlier waves or calls them through an approved Bucket 3 bridge.
2. **JSONL stage log.** Every stage emits one JSON object per line with exactly `stage`, `file`, `line`, `error_type`, `status`, `detail` — `null` for inapplicable `file`/`line`, `error_type: "none"` on passes, `status` one of `pass|fail|fixed|blocked|skipped|manual` — and ends with a summary line. Before plan approval print it as a fenced `jsonl` block in chat; after approval append to `migration_log.jsonl`. No log, or unresolved `fail`/`blocked` lines, means the stage is not complete.
3. **Uncovered Edge Cases — Manual Testing Before Cutover.** The plan includes this section: scenario, why automation does not cover it, `[file:line]`, manual steps, expected result, owner, status. Review at minimum time zones/DST, encodings, concurrency, cron/queues, session and auth coexistence, large payloads, third-party callbacks, environment-specific config, legacy data quirks, rounding, and timeout/failure paths, plus cross-service consistency, partial failure and contract version skew for every cut or bridgeable seam. "None" must list the categories reviewed. Every row must be `passed` or explicitly accepted by the user before cutover.

The JSONL log complements `telemetry.py`; it does not replace it.

## Workflow Checklist

```markdown
- [ ] Etapa 0 — Cartografía (read-only, before Stage 0): framework detection table, coupling metrics, cut map or modular-monolith proof, data contracts per seam, JSONL stage "00-cartografia"
- [ ] Stage 0: Confirm the acquired checkout, initialize telemetry, check CLI prerequisites (`rust-anything --version`, `go-anything version`), confirm build/run commands, capture baseline (RSS, CPU, RPS, p50/p95/p99)
- [ ] Stage Challenge: Answer the devil's-advocate questions with evidence; work the cost model; present before recommending
- [ ] Stage 1: Evidence-Based Architecture Diagnosis table, Impact-Driven Prioritization table, audit, log opportunities and latent bugs, score the decision matrix, classify every capability in the four-bucket matrix (direct / redesign / gap / target-native), write ADRs, write the blueprint (verdict per component), including the `rust-anything analyze` / `go-anything inventory` unit map and every item in [Required blueprint contents](#required-blueprint-contents), static dependency graph with leaf-nodes-up wave order, and the uncovered-edge-cases section
- [ ] Plan validation: present the blueprint to the user and **wait for approval** before any code migration
- [ ] Stage 2: Implement only the chosen and approved path(s) — optimize in place, rewrite, hybrid strangler-fig, or other; port with `rust-anything` or `go-anything` (see Tooling)
- [ ] Verification: tests + A/B parity (max 5 self-heal iterations); security review; observability parity; PGO/LTO for Rust hot paths
- [ ] Go/No-Go: re-challenge with measured results and updated payback; stop, roll back, hold hybrid, or proceed
- [ ] Cutover to production (only after Go/No-Go = proceed and user approval): shadow/canary with numeric rollback triggers, switch traffic, verify, keep the rollback path rehearsed; deploys and DNS only by the user
- [ ] Every stage above: JSONL log emitted with no unresolved fail/blocked entries
- [ ] Report: `modernization_report.md` and, when a Rust port was measured, `migration_infographic.html`
```

Detailed recipes: [references/cartografia.md](references/cartografia.md), [references/challenge.md](references/challenge.md), [references/decision_matrix.md](references/decision_matrix.md), [references/stacks.md](references/stacks.md), [references/web_backend.md](references/web_backend.md), [references/security_review.md](references/security_review.md), [references/observability_rollout.md](references/observability_rollout.md), [references/cost_model.md](references/cost_model.md), [references/examples.md](references/examples.md), [references/anti_patterns.md](references/anti_patterns.md), [references/pos_checklist.md](references/pos_checklist.md), [references/pgo_and_telemetry_guide.md](references/pgo_and_telemetry_guide.md).

--------------------------------------------------------------------------------

## Etapa 0 — Cartografía (read-only, runs before Stage 0)

Once the checkout is available, follow [the Cartografía contract](references/cartografia.md) before confirming commands or measuring the baseline. Log the framework detection table, traced coupling metrics, cut map or modular-monolith justification, and data contracts per seam under `stage: "00-cartografia"`. Reuse this evidence for diagnosis, dependency ordering and manual edge cases.

--------------------------------------------------------------------------------

## Stage 0: Acquisition, Confirmation & Baseline

Confirm the checkout for `{codebase_path}` or `{github_url}`, take `{legacy_language}` and framework from the Etapa 0 framework detection table (do not re-detect), and initialize telemetry:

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

**Headless `agy` runs.** When invoking `agy` headless with `command(*)` permissions, tell it explicitly in the prompt to read and write files through shell commands (`cat`, `sed -n`, `nl -ba`, heredocs), or grant `read_file`; otherwise a denied `read_file` can make it exit `0` with empty stdout and no error. Treat an empty-stdout exit-0 run as a failure and rerun it.

**Headless Codex CLI runs.** Run Codex non-interactively as `codex exec --disable hooks -s read-only "<prompt>"` so external/user hooks cannot block or stall the headless run, and keep the read-only sandbox during planning.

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

If a cheap instrumentation pass is available (slow-query log, `EXPLAIN`, N+1 detectors, profilers), capture it here. It often changes the Challenge answers. For the detected source stack, read [references/stacks.md](references/stacks.md) and propose cheap, reversible optimizations that could change the baseline; apply them only with the user's explicit OK on an isolated branch or copy, never during a read-only planning phase. Do not use a pre-optimization number to justify a rewrite.

--------------------------------------------------------------------------------

### Evidence-Based Architecture Diagnosis (Mandatory Before Challenge)

Never label an architecture by guess or propose an architectural rewrite by fashion. Complete every row from Etapa 0 evidence before Stage Challenge. Before citing any `[file:line]`, verify the exact 1-indexed line with `nl -ba <file>` (or a line-numbered reader); never count lines visually or guess offsets. Before closing any stage — and especially after any reviewer edits `src/*` — re-verify every `[file:line]` citation programmatically: the line is in range, non-empty, and not a `//`, `#` or `/*` comment line instead of the actual code. For an `a-b` range, check only that start `a` and end `b` are in range, non-empty and not comment-only (blank lines inside the range are allowed); exempt audit findings that explicitly quote a blank-line defect. The *Transaction & table boundaries* and *Coupling hotspots* rows cite the coupling metrics tables.

| Dimension | Observed Pattern | Exact `[file:line]` Citations (`>= 2`) | Causes Measured Bottleneck? (`Yes`/`No` + metric link) |
| --- | --- | --- | --- |
| **Module & directory boundaries** | *(monolith, layered MVC, Active Record, modular monolith, hexagonal, microservices)* | | |
| **Dependency / import direction** | *(do domain modules import HTTP controllers, ORMs, or globals?)* | | |
| **Transaction & table boundaries** | *(where transactions start/end; shared tables across modules)* | | |
| **Coupling hotspots** | *(circular imports, god classes, high fan-in/out files)* | | |
| **Execution model (sync vs async)** | *(blocking RPC chains, thread pools, queues/workers)* | | |

**Fail condition:** Any architecture label without `>= 2` `[file:line]` citations, or any proposed architectural rewrite (e.g., hexagonal/microservices) that does not link the current architecture to a measured bottleneck, is **invalid** and blocks the Plan Validation Gate. If the current architecture is *not* the bottleneck, keep it.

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

Decide explicitly **what to migrate and what to leave alone**. Cite source, units, workload and time window for each metric. Rank by contribution to the same measured problem. Substitute relevant desktop metrics or mark gaps `unknown — measure X`.

**Hard rule:** `full_rewrite` is **forbidden** while critical rows remain `unknown` or when `<= 20%` of components drive `>= 80%` of measured pain — prefer `surgical_hotpath`, `extract_service`, `keep_optimize`, or `leave_untouched`.

### Pure Rust vs Equivalent Framework & Future Roadmap Gate

Do not pick a target stack just to mirror legacy code 1:1. Use [references/framework_selector.md](references/framework_selector.md) (including its upgraded Counter-Proposal template) to explicitly evaluate:
- **Pure / thin Rust (`Axum + SQLx`)** when explicit SQL, minimal abstractions, and small binary surface matter most.
- **Batteries-included equivalent (`Loco.rs`, `Tauri v2`, `GPUI`, `Dioxus`, `Slint`, `Iced`)** when the next **12–24 months** of features need CRUD generators, auth, jobs, mailers, or rich UI ergonomics.
- Post-migration implementation and day-2 feature conventions in Rust belong to `rust-framework-playbooks` (Layer 06 inside `migration-suite`).

Scope and implementation are separate. Map each scope to an implementation verdict below for telemetry (e.g. `leave_untouched` → `do_nothing`, `surgical_hotpath` → `pyo3_extension` for a Python kernel).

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

Before designing code, classify **every** source capability into the four buckets defined canonically in `paradigm-migration-planner` (direct equivalent / idiomatic redesign / gap without equivalent / target-native gain). Keep backend-specific blueprint requirements from [references/paradigm_gap_planning.md](references/paradigm_gap_planning.md), and obtain user approval for every Bucket 3 exit and Bucket 4 removal before coding.

### Required blueprint contents

The blueprint must include, or mark "not applicable" with a reason: the Etapa 0 package (framework detection table, coupling metrics, cut map, data contracts); the four-bucket matrix; ADRs plus domain contracts and boundaries; numeric go/no-go thresholds set in advance; the equivalence bar (backed by `rust-anything obligations` or `go-anything` manifests); rollback and kill switches per phase; an explicit comparison per component of Rust vs Go vs optimize vs do nothing; end state per unit (`replace` / `bindings` / `scaffold`); static module dependency graph with leaf-nodes-up wave order; the Uncovered Edge Cases — Manual Testing Before Cutover section; JSONL stage log location; dependency map and FFI, database, auth and observability concerns; phased roadmap where each phase ends with a concrete check; checkpoint policy between phases (default: ask the user for go-ahead between phases/waves unless the user authorizes running straight through); budget; and, after approval, the approval record.

**Plan validation gate (mandatory).** Present the blueprint to the user — the Etapa 0 package first, audit, component map, verdict per component with its strongest counter-argument, the four-bucket matrix and proposed gap exits, ADRs, target architecture, test/parity plan, benchmark plan, phased roadmap, required blueprint contents above, and the `rust-anything analyze` / `go-anything inventory` unit map when relevant. **Do not start Stage 2 until the user validates the plan.** If the user asked for a plan only, stop after the blueprint. Otherwise continue to Stage 2 only after approval. **Compact Mode (automatic for small repos: <= 15 source files or <= 2 candidate units):** keep 100% of the mandatory content (Etapa 0, Rules 1–4, Stage Challenge, recommendation vs counter-proposal, G1, G2 JSONL, G3 manual tests, Plan Gate), but use concise tables and short bullets (target <= 250–350 lines / <= 20–25 KB), with no repetitive prose or restating the same finding across sections.

Derive target boundaries from the cut map and data contracts. Follow the repository’s ADR convention or, if none exists, use concise 10–20 line ADRs in `DECISIONS.md`. **Honest ADR attribution:** never present an accepted plan default as an explicit user choice. Each ADR decision line states its source: *explicit user decision* (quote or paraphrase what the user actually chose), *accepted plan default* ("Accepted recommended plan default upon plan approval — user did not separately vote on this option"), or *implementation decision* (a technical choice made during coding or review that was not in the plan, e.g. MSRV pin, `PUBLIC_BASE_URL`, password-length edge policy — state that it was not separately voted).

--------------------------------------------------------------------------------

## Stage 2: Implement the Chosen Path

Start the `rewrite` bucket only for work that was actually approved **and validated by the user**. Implement **just** the agreed verdicts. Follow the approved checkpoint policy: by default, report and **ask the user for go-ahead between phases/waves** (and between units when using `rust-anything`, which already waits between units), unless the user authorized running straight through.

Select one owner per wave. Use `rust-anything` for supported recorded ports, `migrate-to-rust` for staged custom conversions outside that workflow, or `rust-framework-playbooks` alone for framework-native redesign. Apply only the matching recipes below.

**Planned compatibility states are approved architecture.** A strangler proxy, the `rust-anything` front door with fallback, `hybrid_strangler`, and `scaffold` bindings are deliberate, reversible phases of the approved plan. Do not remove them, or the original, before the planned lift/cutover and the user's approval. Use `deprecation-and-migration` for phased caller cutover and sunsetting.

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
- **Review independently before cutover.** The agent or context that wrote a port does not sign it off. Run a separate adversarial review (the reviewer did not write the port; only findings reproduced by a run count), parity and shadow checks [`parity-and-shadow-testing`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/parity-and-shadow-testing/SKILL.md) and the mandatory [`migration-security-review`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/migration-security-review/SKILL.md) gate before Go/No-Go and cutover.

### Maintainable Code, Clean Docs & Compiler Ground Truth (Mandatory)

- **Compiler & test suite are ground truth:** `rustc`, `cargo fmt --check`, `cargo check --workspace --all-targets`, `cargo clippy --workspace --all-targets -- -D warnings`, and `cargo test --workspace` (or target equivalents) ALWAYS override prose and assumptions. Fix diagnostics at the root (ownership, lifetimes, types, boundaries); **NEVER** silence them with `#[allow(...)]`, `.unwrap()`/`.expect()` on fallible runtime paths, or `.clone()` spam.
- **Zero dead code & zero speculative wrappers:** Never ship unused helpers, single-impl traits, or boilerplate DTO/service/repository layers without an ADR.
- **Minimal reader load:** Keep flat domain-first modules (`<= 400` LOC/file target) with explicit data flow.
- **Clean "why"-only docs + concise ADRs:** Public `///` docs state contracts, invariants, and error cases; inline `//` comments explain *why* (never narrate syntax). Record non-obvious choices in concise 10–20 line ADRs in `DECISIONS.md` (unless the repo already has an ADR convention). See `rust-framework-playbooks` (`references/maintainable-rust.md`) for the full pre-merge diff audit.

### Verification crucible (`test_heal`, max 5)

Write unit, integration, doc, and `proptest` tests (money, taxes, and rounding must use exact decimals — never IEEE `f64` as the source of truth). Run the relevant test suite and, for Rust, `cargo clippy --workspace --all-targets -- -D warnings`. Log every iteration with `log-test-run`. Target 0 failures, 0 clippy warnings, `>= 95%` branch coverage (required for pure domain logic; FFI glue may be exempted when justified), and document any unmet requirement as a blocker.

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
- Is every uncovered edge case manually tested (`passed`) or accepted by the user, and is the JSONL log free of unresolved `fail`/`blocked` entries?
- Decision: **stop**, **roll back**, **hold the hybrid**, or **proceed** (with explicit rollback criteria).

Log with `log-go-nogo`. If the numbers do not support continuing, say so and stop.

--------------------------------------------------------------------------------

### Pre-done review

Before declaring a port done, check measured numbers against [`benchmark-checklist`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/benchmark-checklist/SKILL.md) and show real output (gate results, parity diffs, benchmark numbers), not a claim that it works.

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

After each render, append the full **Uncovered Edge Cases — Manual Testing Before Cutover** section from the parity report to `modernization_report.md`, including results or explicit user acceptances (or categories reviewed if none), and link the JSONL log. The report is incomplete without it.

Give the user a short executive summary: verdicts, measured before/after, payback if infra was a driver, remaining risks, and the go/no-go outcome.

## Standalone Coexistence & Precedence

Inside `migration-suite`, **`migration-suite/SKILL.md` is the sole 6-layer orchestrator** and owns routing across:

- `01-planning`: `modernize-backend` (this skill, owns the Etapa 0 — Cartografía contract), `spring-boot-to-rust`, `codeigniter-to-rust`, `paradigm-migration-planner`
- `02-architecture-and-data`: `system-icd-and-rfc`, `database-migrations`, `deprecation-and-migration`, `working-with-legacy-code`, `rust-go-design-patterns`
- `03-executors` *(LOCKED until approval)*: `rust-anything`, `migrate-to-rust`, `go-anything`, `go-modernize`, `go-test-quality`, `go-ci`, `ci-cd-and-automation`
- `04-verification-and-security`: `parity-and-shadow-testing`, `migration-security-review`, `security-audit`, `contract-testing`, `benchmark-checklist`
- `05-learning-and-principles`: `postmortem-writing`, `correct`
- `06-post-migration`: `rust-framework-playbooks` (framework vertical slices + `maintainable-rust.md` compiler gate)

**Precedence.** The Plan Validation Gate always wins over executor auto-porting (`go-anything` full-app flow, `rust-anything go`/`bridge`), broader `unsafe` defaults (`migrate-to-rust`), and autonomous "proceed without asking" instructions. Before approval, executors may only run read-only inventory or measurement (`rust-anything worth-it`/`profile`/`analyze`, `go-anything inventory`).

## Tooling: rust-anything, go-anything and References

- [references/rust_anything.md](references/rust_anything.md) — `rust-anything` CLI mapping per stage (`worth-it`, `profile`, `analyze`, `bridge`, `record`, `diff`, `bench`, `gate`, `app record`, `app front-door`, `app wire`, `obligations --check`, `app lift`).
- [references/go_anything.md](references/go_anything.md) — `go-anything` CLI mapping per stage (`inventory`, `migration.json`, `migration-app.json`, `capture`, `compare`, `gate`, `app *`).
- [references/paradigm_gap_planning.md](references/paradigm_gap_planning.md) — backend blueprint requirements (canonical 4-bucket methodology lives in `paradigm-migration-planner`).

## Bundled Resources

- [`scripts/telemetry.py`](scripts/telemetry.py) — telemetry CLI (extended from Google's script), including `cost-estimate`
- [references/cartografia.md](references/cartografia.md) — Etapa 0 — Cartografía contract (framework detection, coupling metrics, cut map, data contracts)
- [references/challenge.md](references/challenge.md) — Challenge and go/no-go protocol
- [references/framework_selector.md](references/framework_selector.md) — concrete target framework selector and mandatory counter-proposal template (SaaS, high-throughput API/proxy, hot-path FFI vs sidecar, CLIs, data/workers, desktop apps with WebView (Tauri v2, Wails, Dioxus) or native/GPU Rust GUI (egui, iced, Slint, GPUI), plus Rust backend, data-layer, web UI, TUI, mobile shared-core, and games options).
- [references/laravel_migration.md](references/laravel_migration.md) — complete Laravel (PHP) <-> Go / Rust migration playbook (optimize in place with Octane/FrankenPHP, strangler-fig, full rewrite, and non-1:1 concept mapping).
- [references/php_to_rust_migration.md](references/php_to_rust_migration.md) — PHP -> Rust playbook for plain PHP / PHP-FPM, Symfony, Laravel and legacy PHP. In the suite use only `codeigniter-to-rust` for CI3/CI4.
- [references/desktop_migration.md](references/desktop_migration.md) — plan-first desktop app migration playbook (Electron -> Tauri v2 / Wails / Electron + `napi-rs`; Qt / WPF / WinForms / JavaFX / Swing / Tk -> native Rust GUI or GPUI), native GUI maturity tiers, Dioxus, Tauri v2, and GPUI deep-dives, desktop baseline metrics, WebView/IPC/OS/distribution gaps, security gate, and incremental shell swap.
- [references/vb_microsoft_db_migration.md](references/vb_microsoft_db_migration.md) — Visual Basic (VB6 / VBA / VB.NET WinForms) + MS Access (`.mdb`/`.accdb`) / SQL Server (T-SQL) playbook: Etapa 0 `.vbp`/`.vbproj`/MySQL-`.frm` markers, multi-variant repos, VB semantics, ADO/DAO/RDO/ADODB interop, Jet/T-SQL extraction and drift, Crystal Reports, COM/OCX/Registry, legacy security checklist, 32-bit desktop baseline, G3 edge cases, enterprise multi-project VB6 + SQL Server checks (§15) with enterprise security red flags, and .NET in-place counter-proposal.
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
- [references/paradigm_gap_planning.md](references/paradigm_gap_planning.md) — backend blueprint checklist for the shared four-bucket plan
