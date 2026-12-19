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

Derived from Google's [migrate-to-rust](https://github.com/google/skills/tree/main/skills/developers/migrate-to-rust) skill (Apache-2.0). See [NOTICE](NOTICE).

Do **not** migrate everything to Rust by default. Inventory the system, measure it, **challenge the premise**, then pick a justified verdict for each component. Rust is one option, not the goal.

Act as a skeptical systems architect, performance engineer, and migration lead. Record telemetry with [`scripts/telemetry.py`](scripts/telemetry.py).

## Execution Contract

1. **Stage 0 confirmation gate.** After cloning external code and inspecting build files, present the resolved build command, run/load-test command, and working directory, and **obtain confirmation before compiling or executing cloned code**. For local code the user already asked you to run, or once confirmation is granted, proceed.
2. **Mandatory Challenge stage.** After the baseline and **before any recommendation or implementation**, complete [Stage Challenge](#stage-challenge-devils-advocate). Do not skip it because the user asked to "just migrate to Rust." Present the write-up to the user and wait if they need to decide.
3. **Measured evidence only.** Verdicts need measurements (or an explicit "unknown — measure X" that is then measured). Do not justify a rewrite with generic claims.
4. **Per-component decisions.** Use the matrix in [references/decision_matrix.md](references/decision_matrix.md). For every verdict, list the strongest counter-argument.
5. **Bounded self-heal (max 5).** On test, clippy, or A/B parity failure: log it, fix the root cause, re-test, at most **5** iterations (or 15 minutes per phase). Then record the gap instead of looping.
6. **Rust definition of done** (only for components actually rewritten in Rust): `#![forbid(unsafe_code)]`, `0` `cargo clippy` warnings, unit/integration/doc/`proptest` tests targeting `>= 95%` branch coverage (document exceptions), A/B parity, and PGO/LTO when it applies (or omit cleanly if `llvm-profdata` is unavailable).
7. **Go/no-go gate.** After parity and benchmarks, re-run Challenge with the new numbers before expanding scope or cutting over. See [Stage Go/No-Go](#stage-gono-go-re-challenge-with-results).
8. **Plan first, validated by the user.** Stage 0 (baseline), Stage Challenge and the Stage 1 blueprint/plan must be complete and **validated by the user before any code migration**: no porting, scaffolding (`rust-anything bridge`, `app front-door`), Go implementation, `enable`, or other code changes until the user approves the blueprint. Before that approval, migration tools may only be used for read-only inventory or measurement (`rust-anything worth-it` / `profile` / `analyze`, `go-anything inventory`).

## Workflow Checklist

```markdown
- [ ] Stage 0: Acquire repo, init telemetry, confirm build/run commands, capture baseline (RSS, CPU, RPS, p50/p95/p99)
- [ ] Stage Challenge: Answer the devil's-advocate questions with evidence; work the cost model; present before recommending
- [ ] Stage 1: Audit, log opportunities and latent bugs, score the decision matrix, write the blueprint (verdict per component), including the `rust-anything analyze` / `go-anything inventory` unit map
- [ ] Plan validation: present the blueprint to the user and **wait for approval** before any code migration
- [ ] Stage 2: Implement only the chosen and approved path(s) — optimize in place, rewrite, hybrid strangler-fig, or other; port with `rust-anything` or `go-anything` (see Tooling)
- [ ] Verification: tests + A/B parity (max 5 self-heal iterations); security review; observability parity; PGO/LTO for Rust hot paths
- [ ] Go/No-Go: re-challenge with measured results and updated payback; stop, roll back, hold hybrid, or proceed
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

**Plan validation gate (mandatory).** Present the blueprint to the user — audit, component map, verdict per component with its strongest counter-argument, target architecture, test/parity plan, benchmark plan, phased roadmap, and the `rust-anything analyze` / `go-anything inventory` unit map when relevant. **Do not start Stage 2 until the user validates the plan.** If the user asked for a plan only, stop after the blueprint. Otherwise continue to Stage 2 only after approval.

To design the target architecture and its blast radius before proposing it, use the pstack skills [`architect`](../architect/SKILL.md) and [`blast-radius`](../blast-radius/SKILL.md); to understand existing code first, use [`how`](../how/SKILL.md) and [`why`](../why/SKILL.md).

--------------------------------------------------------------------------------

## Stage 2: Implement the Chosen Path

Start the `rewrite` bucket only for work that was actually approved **and validated by the user**. Implement **just** the agreed verdicts.

- **keep_optimize:** indexes and query plans, caching, gunicorn/uvicorn or worker tuning, I/O and pool settings, optional PyPy. Re-measure against the same baseline.
- **hybrid_strangler:** keep the existing app on the domain core; put a proxy (Caddy, nginx, or Cloudflare) in front; move one route at a time; share the database with **backward-compatible** schema changes only; migrate sales/payments last. Details in [references/web_backend.md](references/web_backend.md).
- **rewrite_rust_axum / rewrite_rust_loco:** scaffold with `#![forbid(unsafe_code)]`, `<= 400` LOC per file target, rustdoc. Axum for small services; Loco + SeaORM for the core. Data, auth, jobs, admin, files, email, deploy, and rollback checklists are in the web reference.
- **pyo3_extension:** isolate the kernel, expose it via PyO3/maturin, keep the Python API stable, A/B the outputs. With `rust-anything`: `bridge` → `record` → port `src/port.rs` → `build` → `diff` → `bench` → `gate` → `enable` (see [references/rust_anything.md](references/rust_anything.md)).
- **rewrite_go:** same parity, measurement, and rollback discipline as a Rust rewrite. With `go-anything`: case manifests, `capture` baseline/candidate, `compare`, `gate`; whole apps use `migration-app.json` and `app status` / `app gate` / `app verify` (see [references/go_anything.md](references/go_anything.md)).
- **Whole app or strangler to Rust:** `rust-anything app record` → `app front-door` → port units → `app wire` → `obligations --check` → `app lift`.

Re-benchmark after each meaningful change (`optimized_legacy`, `safe_rust`, `soa_simd`, `pgo_lto`, or a named component stage) with the same RSS / RPS / percentile fields.

### Verification crucible (`test_heal`, max 5)

Write unit, integration, doc, and `proptest` tests (money, taxes, and rounding must use exact decimals — never IEEE `f64` as the source of truth). Run the relevant test suite and, for Rust, `cargo clippy --all-targets`. Log every iteration with `log-test-run`. Target 0 failures, 0 clippy warnings, `>= 95%` coverage, or document the gap.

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

Before declaring a port done, run the pstack adversarial review [`interrogate`](../interrogate/SKILL.md) on the diff when available, and apply [`principle-prove-it-works`](../principle-prove-it-works/SKILL.md): show real output (gate results, parity diffs, benchmark numbers), not a claim that it works.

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

## Tooling: rust-anything, go-anything and pstack

- [references/rust_anything.md](references/rust_anything.md) — `rust-anything` CLI mapping per stage (`worth-it`, `profile`, `analyze`, `bridge`, `record`, `diff`, `bench`, `gate`, `app record`, `app front-door`, `app wire`, `obligations --check`, `app lift`). Upstream skill: [`../rust-anything/SKILL.md`](../rust-anything/SKILL.md).
- [references/go_anything.md](references/go_anything.md) — `go-anything` CLI mapping per stage (`inventory`, `migration.json`, `migration-app.json`, `capture`, `compare`, `gate`, `app *`). Upstream skill: [`../go-anything/SKILL.md`](../go-anything/SKILL.md).
- pstack (when installed): `how`, `why`, `architect`, `blast-radius` for understanding and planning; `interrogate` and `principle-prove-it-works` for verification. pstack never overrides the plan-validation gate.

## Bundled Resources

- [`scripts/telemetry.py`](scripts/telemetry.py) — telemetry CLI (extended from Google's script), including `cost-estimate`
- [references/challenge.md](references/challenge.md) — Challenge and go/no-go protocol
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
