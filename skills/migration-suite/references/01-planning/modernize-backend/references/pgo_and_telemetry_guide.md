# Engineering Standards, Telemetry & PGO

This reference adapts Google's migrate-to-rust engineering standards,
blueprint shape, telemetry recipes, and LLVM PGO pipeline for
`modernize-backend`. Original: <https://github.com/google/skills/tree/main/skills/developers/migrate-to-rust>
(Apache-2.0). See [../NOTICE](../NOTICE).

Telemetry commands are implemented by [`scripts/telemetry.py`](../scripts/telemetry.py).
Resolve `{skill_dir}` as the directory that contains `SKILL.md`.

PGO, `forbid(unsafe_code)`, clippy, and SoA/SIMD apply **only to components
actually rewritten in Rust**. Optimize-in-place, hybrid, Go, and PyO3 work
still log benchmarks, tests, and parity, but they skip Rust-only steps.

## 1. Standards (when writing Rust)

1. **`#![forbid(unsafe_code)]`** at the crate root (`src/lib.rs`,
   `src/main.rs`). No raw pointer games. Document any unavoidable exception
   (there should be none in application code).
2. **Performance staircase, measured:** `legacy_baseline` → (optional)
   `optimized_legacy` after keep-and-optimize work → `safe_rust` → optional
   `soa_simd` for compute kernels → `pgo_lto`. Web services log RSS, RPS,
   and p50/p95/p99 at each stage, not only wall-clock.
3. **Simplify call sites:** shrink nesting, kill hidden global mutable
   state, prefer typed domain methods.
4. **File hygiene:** target `<= 400` LOC per file (hard ceiling 600).
5. **Docs:** `//!` on modules, `///` on public items, runnable doc-tests
   where they add value.
6. **Verification crucible:** target `>= 95%` branch coverage with unit,
   integration, doc, and `proptest` tests. Log every run (`log-test-run`),
   max 5 self-heal iterations, then document leftover failures.
7. **A/B parity:** same inputs, both systems, documented epsilon for
   numeric kernels; status + JSON + DB side effects for HTTP. Log
   `log-parity-run`, max 5 iterations.

Money and tax must use exact decimals, never `f64` as the source of truth.

## 2. Blueprint shape (Stage 1)

1. **Audit, census, latent bugs** — from `migration_telemetry.json`, plus
   the Challenge write-up (bottleneck, cheaper fixes, whether migration is
   justified).
2. **Component map and verdicts** — table of component, scores, verdict,
   justification, and counter-argument. Not every row is a Rust module.
3. **Target architecture** — what stays, what is peeled, what is rewritten
   (Axum vs Loco vs PyO3 vs Go), proxy and data-ownership sketch.
4. **API / call-site changes** — before/after only where behavior or
   interfaces change.
5. **Test, parity, and benchmark plan** — including representative load
   and rollback criteria.
6. **Phased roadmap and open questions.**

## 3. Telemetry recipes

### Init, scan, baseline (`discovery`)

```bash
python3 "{skill_dir}/scripts/telemetry.py" init \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --project-name "{project_name}" --legacy-lang "{legacy_language}"

python3 "{skill_dir}/scripts/telemetry.py" start-bucket \
  --telemetry "{workspace_dir}/migration_telemetry.json" --bucket discovery

python3 "{skill_dir}/scripts/telemetry.py" scan-codebase \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --phase before --dir "{legacy_src_dir}"

python3 "{skill_dir}/scripts/telemetry.py" log-benchmark \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --stage legacy_baseline --label "1. Legacy baseline" \
  --wall-time-ms {p50_or_mean_ms} --peak-rss-mb {rss} \
  --rps {rps} --p50-ms {p50} --p95-ms {p95} --p99-ms {p99} \
  --cpu-pct {cpu} --notes "Representative load; limiter = {limiter}."
```

### Challenge (`challenge`)

```bash
python3 "{skill_dir}/scripts/telemetry.py" start-bucket \
  --telemetry "{workspace_dir}/migration_telemetry.json" --bucket challenge

python3 "{skill_dir}/scripts/telemetry.py" log-challenge \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --migration-needed "{yes/no/unclear and why}" \
  --bottleneck "{code|queries|n+1|infra|cache|architecture|other}" \
  --do-nothing "{6-12 month outcome}" \
  --benefit-worth-cost "{yes/no and the comparison}" \
  --benchmarks-representative "{yes/no and gaps}" \
  --hidden-costs "{list}" \
  --cheaper-fix "{what was tried or will be tried}" \
  --assumption-challenged "{premise or self-bias}" \
  --hypothesis "{falsifiable statement}" \
  --decision "{stop|measure_more|proceed_to_blueprint}"
```

### Opportunities (`blueprint`) and component verdicts (`decide`)

```bash
python3 "{skill_dir}/scripts/telemetry.py" start-bucket \
  --telemetry "{workspace_dir}/migration_telemetry.json" --bucket blueprint

python3 "{skill_dir}/scripts/telemetry.py" log-opportunity \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --category latent_bug --title "…" --file "…" --description "…"
# categories: latent_bug, performance, safety, hygiene, architecture

python3 "{skill_dir}/scripts/telemetry.py" start-bucket \
  --telemetry "{workspace_dir}/migration_telemetry.json" --bucket decide

python3 "{skill_dir}/scripts/telemetry.py" log-component \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --name "checkout-api" \
  --verdict keep_optimize \
  --scores "load=4,ram_cpu=3,skills=5,ecosystem=4,risk=2,time=4,maintainability=4" \
  --justification "p95 is the N+1 on order lines, not Python itself." \
  --counter-argument "If traffic triples, worker RAM may still force a sidecar."
```

Valid `--verdict` values: `do_nothing`, `keep_optimize`, `pyo3_extension`,
`rewrite_rust_axum`, `rewrite_rust_loco`, `hybrid_strangler`, `rewrite_go`.

### Implement, tests, parity

Use buckets `rewrite`, `test_heal`, and `parity` as in the original skill.
`log-test-run` and `log-parity-run` are unchanged. After keep-and-optimize
or a new service, log another benchmark (`--stage optimized_legacy`,
`safe_rust`, a component name, or `pgo_lto`) including RPS and percentiles.

### Go/no-go (`go_nogo`)

```bash
python3 "{skill_dir}/scripts/telemetry.py" start-bucket \
  --telemetry "{workspace_dir}/migration_telemetry.json" --bucket go_nogo

python3 "{skill_dir}/scripts/telemetry.py" log-go-nogo \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --decision proceed \
  --reason "p95 dropped 3.1x on representative checkout load; parity 100/100; rollback = error rate > 0.5% or any close-report drift."
```

`--decision` is one of: `stop`, `roll_back`, `hold_hybrid`, `proceed`.

## 4. PGO workflow (`pgo_bench`, Rust only)

```bash
python3 "{skill_dir}/scripts/telemetry.py" start-bucket \
  --telemetry "{workspace_dir}/migration_telemetry.json" --bucket pgo_bench
```

1. Locate `llvm-profdata` under `rustc --print sysroot` (or `which llvm-profdata`).
2. In `Cargo.toml`:

   ```toml
   [profile.release]
   opt-level = 3
   lto = "fat"
   codegen-units = 1
   panic = "abort"
   ```

3. `RUSTFLAGS="-Cprofile-generate=./pgo-data" cargo build --release`
4. Run 3–5 representative workloads (for an API: the same load script used
   in the baseline).
5. `{llvm_profdata} merge -o ./pgo-data/merged.profdata ./pgo-data`
6. `RUSTFLAGS="-Cprofile-use=./pgo-data/merged.profdata -Cllvm-args=-pgo-warn-missing-function" cargo build --release`

**Fallback if `llvm-profdata` is missing:** rebuild with
`RUSTFLAGS="-C target-cpu=native -C opt-level=3 -C lto=fat -C codegen-units=1"`
and record that in `--notes`. If even that is impractical, omit `pgo_lto`
cleanly and say why.

Re-run tests and A/B parity on the optimized binary, then
`log-benchmark --stage pgo_lto` with RSS / RPS / percentiles.

## 5. Final census and reports

```bash
python3 "{skill_dir}/scripts/telemetry.py" scan-codebase \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --phase after --dir "{impl_dir}" \
  --coverage-pct {pct} --clippy-warnings 0

python3 "{skill_dir}/scripts/telemetry.py" log-spotlight \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --explanation "…" --legacy-file "…" --legacy-code "…" \
  --rust-file "…" --rust-code "…"

python3 "{skill_dir}/scripts/telemetry.py" set-story \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --headline "…" --intro "…" \
  --ch1-narrative "What I found, including whether a rewrite was justified" \
  --ch2-narrative "What I chose per component and what I left alone" \
  --ch3-narrative "Tests and self-heal" \
  --ch4-narrative "Parity" \
  --ch5-narrative "Measured staircase and go/no-go"

python3 "{skill_dir}/scripts/telemetry.py" end-bucket \
  --telemetry "{workspace_dir}/migration_telemetry.json" --bucket go_nogo

python3 "{skill_dir}/scripts/telemetry.py" render-report \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --out "{output_dir}/modernization_report.md"

python3 "{skill_dir}/scripts/telemetry.py" render-infographic \
  --telemetry "{workspace_dir}/migration_telemetry.json" \
  --out "{output_dir}/migration_infographic.html" \
  --scope-summary "{what changed and what was left alone}"
```

The first-person story must mention components that were *not* rewritten and
why. The HTML infographic is most useful when a Rust port was actually
benchmarked; the markdown report is the primary deliverable in every case.
