# rust-anything in the modernize-backend workflow

[`rust-anything`](https://github.com/erkamyaman/rust-anything) (MIT, CLI v6.3.0) ports code to Rust one verified unit at a time, or a whole app, and checks each port against recordings of the original's behavior. It supplies ground truth; the agent writes the Rust. The upstream workflow skill is bundled at [`rust-anything/SKILL.md`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/rust-anything/SKILL.md).

**Gate:** Inside `migration-suite`, `migration-suite` is the sole 6-layer orchestrator (standalone: `modernize-backend` is the orchestrator); `rust-anything` is an executor that runs only approved verdicts. `rust-anything` never changes *whether* to migrate. Stage 0 (baseline), Stage Challenge and the Stage 1 blueprint must be done and **validated by the user** before any `bridge`, `record` for porting, `app front-door`, port code, or `enable`. Before validation, only read-only or measurement commands are allowed (`worth-it`, `profile`, `analyze`, `obligations`, `doctor`), and only within the Stage 0 confirmation gate for executing cloned code.

The names `app_record`, `app_front_door`, `app_wire` and `app_lift` are the MCP tool names; on the CLI they are `rust-anything app record`, `app front-door`, `app wire` and `app lift`.

## Install

```bash
npm install -g rust-anything      # or: cargo install rust-anything
rust-anything --version
rust-anything doctor
```

## Where each command fits

| Stage | Command | Purpose |
| :-- | :-- | :-- |
| Stage 0 baseline | `rust-anything worth-it <repo> -- <workload>` | Run a real workload once and answer from the measured ceiling: "keep the original" if porting all project code could not reach the target, else which function deserves a closer look. |
| Stage 0 baseline | `rust-anything profile <repo> -- <workload>` | Hot functions, their callers, and loops to batch, under the language's profiler. Helps decide whether the bottleneck is app code or DB/network. |
| Stage 1 plan | `rust-anything analyze <repo>` | Map the repository and write a ranked, ordered migration plan of portable units. Input to the blueprint, not a decision. |
| Stage 1 plan | `rust-anything obligations <repo>` | Inventory of what the original offers: exports, commands, flags, routes, env vars, deliberate failure points. |
| **User validates the blueprint** | — | Stop here until the user approves the verdict per component. |
| Stage 2, hot unit (`pyo3_extension`, napi-rs, etc.) | `bridge <unit> --end-state <replace\|bindings\|scaffold>` → `record` → write `src/port.rs` → `build` → `diff` → `bench` → `shadow` → `gate` | Scaffold bindings for one unit, record the original's outputs, port, replay recorded cases, time original vs Rust, run side by side, check definition of done. |
| Stage 2, hot unit | `enable` / `disable` | Switch a gated port on (one marked block rebinds callers) or off. Only after `gate` passes and rollout is approved. |
| Stage 2, whole app / strangler | `app record` → `app front-door` → `app wire` → `obligations <repo> --check` → `app lift` | Record whole-app behavior (CLI trycmd files or HTTP cases), scaffold the Rust entry point that falls back to the original, hand commands/routes to gated units (with kill switch `RUST_ANYTHING_UNIT_<NAME>=original`), list undecided obligations, and finally make it a pure Rust app once replay passes with fallback 0. |
| Verification | `diff`, `fuzz`, `coverage`, `contract --check`, `app replay`, `app drift` | Parity evidence for the A/B parity step and the report. |
| After lift | `app drift` | CI check that recordings still describe the original. |

## Hot-unit cycle (after approval)

```bash
rust-anything analyze .
rust-anything bridge <repo> <unit> --end-state <replace|bindings|scaffold>   # ask the user the end state first
rust-anything record <crate>
# write the Rust in src/port.rs
rust-anything build <crate>
rust-anything diff <crate>
rust-anything bench <crate>
rust-anything gate <crate>
# only when gate passes and rollout is approved:
rust-anything enable <crate>
```

## Whole-app cycle (after approval)

```bash
rust-anything app record . -- <original command>
rust-anything app front-door .
# port units one at a time with the hot-unit cycle above
rust-anything app wire . <unit>
rust-anything obligations . --check
rust-anything app lift .
```

## Definition of done

A unit is done only when `rust-anything gate` passes **and** the modernize-backend Rust definition of done holds: `#![forbid(unsafe_code)]` by default (only minimal, isolated `unsafe` in FFI/PyO3/napi boundary glue, with `// SAFETY:` and an ADR approved by the user), 0 clippy warnings, `>= 95%` branch coverage as a verifiable target that is required for pure domain logic (FFI glue may be exempted when justified), A/B parity, PGO/LTO when applicable. Where upstream `rust-anything` allows `unsafe` with `// SAFETY:` more broadly, this stricter rule wins. A whole app is done only when `rust-anything obligations <repo> --check` lists nothing and `app lift` has passed, plus the Stage Go/No-Go re-challenge with measured results.

## Checkpoints and planned compatibility states

- After the blueprint is approved, follow the approved checkpoint policy: by default ask the user for go-ahead between phases/waves and between units (`rust-anything` already waits for go-ahead before the next unit), unless the user authorized running straight through.
- The front door with fallback, kill switches and `scaffold` bindings are planned, reversible compatibility states of the approved architecture, not throwaway compatibility; do not remove them before the planned `app lift` and the user's approval.

## Notes

- `rust-anything go --agent <agent> -- <workload>` runs the hot-path loop end to end. Do not use it before the user has approved the blueprint, because it bridges and ports automatically.
- Recordings and shadow captures can contain real inputs or outputs. Keep them local and out of public repos unless reviewed.
- Use `rust-anything explain <topic>` for short docs instead of reading the source.
