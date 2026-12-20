# Clean Code, Minimal Surface & Day-2 Documentation Standard

Mandatory for every Rust migration and post-migration feature PR. Code is read 10x more often than it is written — someone opening this repository tomorrow must understand **what it does, why it is structured this way, and where to add a feature** in minutes.

## 1. Minimal Surface & Zero Bloat

- **Zero dead code:** Delete unused functions, structs, feature flags, commented-out legacy translations, and empty scaffolded files immediately. Do not leave `#[allow(dead_code)]` on production modules.
- **Zero speculative abstractions:** Do not create single-implementation traits, generic `Repository<T>` / `Service<T>` wrappers, or one-line helper functions used only once. Introduce a trait **only** when there are at least two real implementations (or a documented test seam for an external I/O boundary).
- **Flat, domain-first modules:** Organize by feature/domain (`orders`, `auth`, `billing`) rather than deep Java/OOP folder hierarchies (`controllers/impl/services/dto/mappers`). Target `<= 400` LOC per file; split only along genuine domain boundaries.
- **Explicit data flow over macro magic:** Prefer plain functions, structs, enums, and `Result<T, E>` over custom proc-macros or hidden global state.

## 2. Clean, "Why"-Focused Documentation (No Verbose Filler)

- **Doc comments (`///`) on public boundaries only:** Explain **contracts, invariants, error cases, and units** (e.g. "Prices are integer minor units (cents); never float"). Never restate the function name or parameter types.
- **Inline comments (`//`) explain *why*, never *what*:** Comment only non-obvious invariants, protocol quirks, workarounds, ordering constraints, or `// SAFETY:` proofs. Delete comments that narrate obvious Rust syntax.
- **Concise ADRs in `DECISIONS.md` (10–20 lines each):** Record every non-obvious architectural choice (framework choice, pure Rust vs framework, DB/ORM choice, parity quirk, gap exit) with four short bullets:
  1. **Context** (what problem or metric forced a choice)
  2. **Decision** (what we chose)
  3. **Alternatives rejected** (and why)
  4. **Consequences / revisit trigger** (what metric or requirement would change this decision)
- **Living `README.md`:** Keep a short 1-page orientation: architecture map (which folder owns what), how to run locally, how to run tests, and a 3-step recipe for adding a new feature.

## 3. Day-2 Verification Gate (Before Merging Any Change)

Every migration unit and post-migration feature PR must pass:

```bash
cargo fmt --check
cargo clippy --all-targets -- -D warnings
cargo test
```

Plus:
- `#![forbid(unsafe_code)]` at crate root by default (isolate any required FFI `unsafe` in a dedicated glue module with `// SAFETY:` comments and an ADR).
- Exact decimal/integer types for money, taxes, and financial rounding — never `f32`/`f64`.
- No secrets, hardcoded tokens, or environment-specific paths in code or tests.
