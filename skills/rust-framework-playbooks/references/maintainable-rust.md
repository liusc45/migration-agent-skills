# Compiler-as-Ground-Truth, Minimal Surface & Day-2 Documentation Standard

Mandatory for every Rust migration wave and post-migration feature PR. Code is read 10x more often than it is written — someone opening this repository tomorrow must understand **what it does, why it is structured this way, and where to add a feature** in minutes.

## 1. Compiler Is Ground Truth (Rule 5 — Non-Negotiable)

**`rustc`, `cargo fmt --check`, `cargo check --workspace --all-targets`, `cargo clippy --workspace --all-targets -- -D warnings`, and `cargo test --workspace` ALWAYS override prose, playbooks, blog posts, and assumptions.**

Every migration unit and post-migration PR must pass all of these checks with live command output:

```bash
cargo fmt --check
cargo check --workspace --all-targets
cargo clippy --workspace --all-targets -- -D warnings
cargo test --workspace
```

Cover all affected workspace members and the target/feature combinations used in CI. Host checks alone cannot verify WASM or mobile builds. Stop on any failed or missing required check. Record the command, exit code and output, fix the cause and rerun before proceeding. In CI add `--locked` to check, clippy and test before any `--` separator. On dependency changes also run `cargo audit` (or `cargo deny check`) when available; otherwise log it as `skipped`.

### Explicitly Forbidden Shortcuts (Fail Review Immediately)

- **Silencing diagnostics with `#[allow(...)]`** (or `#![allow(...)]`).
- **`.unwrap()` or `.expect()` on runtime, I/O, parsing, or request paths.** Return `Result<T, E>` and propagate with `?`. Allowed only in tests or provably infallible static invariants.
- **`.clone()` spam or spraying `Arc<Mutex<_>>` to appease the borrow checker.** Fix ownership, borrowing, lifetimes, or data flow at the root instead of copying or locking around the symptom.
- **`unsafe` outside isolated, ADR-approved FFI glue.** Keep `#![forbid(unsafe_code)]` at crate root by default; isolate unavoidable FFI `unsafe` in a separate boundary crate outside the crate that forbids unsafe code with `// SAFETY:` proofs.

When a compiler or clippy error disagrees with this playbook or an assumption, **trust the compiler**, inspect the resolved version in `Cargo.lock` or `cargo tree`, and fix the root cause.

## 2. Minimal Surface & Zero Bloat

- **Zero dead code:** Delete unused functions, structs, obsolete flags, commented-out legacy translations, and empty scaffolded files. Retain approved coexistence and rollback mechanisms until retirement is authorized.
- **Zero speculative abstractions:** Do not create single-implementation traits, generic `Repository<T>` / `Service<T>` wrappers, or one-line helper functions used only once. Introduce a trait **only** when there are at least two real implementations (or an ADR-justified test seam for an external I/O boundary).
- **Flat, domain-first modules:** Organize by feature/domain (`orders`, `auth`, `billing`) rather than deep Java/OOP folder hierarchies (`controllers/impl/services/dto/mappers`). Target `<= 400` LOC per file; split only along genuine domain boundaries.
- **Explicit data flow over macro magic:** Prefer plain functions, structs, enums, and `Result<T, E>` over custom proc-macros or hidden global state.

## 3. Clean, "Why"-Focused Documentation (No Verbose Filler)

- **Doc comments (`///`) on public boundaries only:** Explain **contracts, invariants, error cases, and units** (e.g. "Prices are integer minor units (cents); never float"). Never restate the function name or parameter types.
- **Inline comments (`//`) explain *why*, never *what*:** Comment only non-obvious invariants, protocol quirks, workarounds, ordering constraints, or `// SAFETY:` proofs. Delete comments that narrate obvious Rust syntax.
- **Concise ADRs in `DECISIONS.md` (10–20 lines each):** Follow an existing repository's ADR directory convention first (e.g., `docs/adr/`); otherwise record every non-obvious architectural choice (framework choice, pure Rust vs framework, DB/ORM choice, parity quirk, gap exit) in `DECISIONS.md` with four short bullets:
  1. **Context** (what problem or metric forced a choice)
  2. **Decision** (what we chose)
  3. **Alternatives rejected** (and why)
  4. **Consequences / revisit trigger** (what metric or requirement would change this decision)
- **Living `README.md`:** Keep a short 1-page orientation: architecture map (which folder owns what), how to run locally, how to run tests, and a 3-step recipe for adding a new feature.

## 4. Pre-Merge Diff Audit Checklist (Pass/Fail)

Before marking any migration wave or Day-2 PR complete, verify every line:

- [ ] `cargo fmt --check`, `cargo check --workspace --all-targets`, `cargo clippy --workspace --all-targets -- -D warnings`, and `cargo test --workspace` exited `0` (real output pasted).
- [ ] Zero diagnostic suppressions via `#[allow(...)]`.
- [ ] Zero `.unwrap()` / `.expect()` on fallible runtime paths; zero `.clone()` workarounds dodging borrowing.
- [ ] Zero `#[allow(dead_code)]`, unused imports/stubs, or commented-out legacy code.
- [ ] Zero single-implementation traits or Java-style `controllers/impl/services/dto/mappers` layers without an ADR.
- [ ] Files stay near `<= 400` LOC along genuine domain boundaries.
- [ ] Exact decimal/integer types for money, taxes, and financial rounding — never `f32`/`f64`.
- [ ] Inline comments explain *why* (zero syntax narration); non-obvious choices recorded in `DECISIONS.md` (or existing repo ADR directory).
- [ ] Zero secrets, hardcoded tokens, or environment-specific paths in code or tests.
- [ ] Day-2 bug fix: the failing regression test was written first and confirmed to fail for the intended reason.
