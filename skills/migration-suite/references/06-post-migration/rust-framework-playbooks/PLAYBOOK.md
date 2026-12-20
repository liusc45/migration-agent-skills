---
name: rust-framework-playbooks
description: >-
  Curated post-migration implementation and day-2 maintenance playbooks for Rust
  frameworks across backend (Axum + SQLx, Loco.rs, Actix Web, Salvo, SeaORM,
  Tonic), desktop GUI (Tauri v2, GPUI, Dioxus, Slint, Iced, egui), and web,
  mobile, TUI, CLI, and games (Leptos, UniFFI, Ratatui, Clap, Bevy). Covers
  adding new features post-migration, testing idioms, real production pitfalls,
  minimal-surface clean code discipline, and the Compiler-as-Ground-Truth gate.
---

# Rust Framework Playbooks — Implementation & Day-2 Maintenance

Migrating a system is only half the job; **maintaining it and shipping new features six months later is the real test**. Use this skill **after** a target Rust framework has been selected and the migration plan approved.

## 1. Layer 01 -> Layer 06 Handoff

Framework selection, Pure/Thin Rust vs batteries-included comparison, counter-proposals, and 12–24 month roadmap checks live **solely in Layer 01** (`modernize-backend/references/framework_selector.md`). Do not duplicate that selection matrix here. For an approved framework-native slice, own implementation without either Layer 03 porter. During recorded or staged ports use only the shared audit. For day-2 work on an established stack, retain the existing target. For implementation, open only the domain reference for the chosen framework plus [references/maintainable-rust.md](references/maintainable-rust.md).

## 2. Progressive Reference Index

Open **only** the playbook for the chosen domain plus the mandatory maintainability & compiler standard:

- **Compiler Gate, Clean Code & Day-2 Documentation (Mandatory):** [references/maintainable-rust.md](references/maintainable-rust.md) — **Compiler is Ground Truth**, forbidden shortcuts, minimal surface, zero dead code, "why"-only docs, concise ADRs, and pre-merge diff audit.
- **Backend, APIs, Data & RPC:** [references/backend-web.md](references/backend-web.md) — Axum + SQLx, Loco.rs, Actix Web, Salvo, SeaORM, Tonic.
- **Desktop & Native GUI:** [references/desktop-gui.md](references/desktop-gui.md) — Tauri v2, GPUI, Dioxus, Slint, Iced, egui.
- **Web (WASM), Mobile FFI, TUI, CLI & Games:** [references/web-mobile-tui-games.md](references/web-mobile-tui-games.md) — Leptos, UniFFI, Ratatui, Clap, Bevy.

## 3. Day-2 Feature Addition Protocol

When adding a new feature to a migrated Rust codebase:

1. **Check feature flags in `Cargo.toml` and resolved versions in `Cargo.lock` or `cargo tree`** before writing code (APIs shift between major/minor versions: e.g. Axum 0.7 `/:id` vs 0.8 `/{id}`, Tonic <=0.13 `tonic-build` vs 0.14+ `tonic-prost-build`, Tauri v1 vs v2 capabilities, SeaORM 1.x vs 2.x, Iced 0.12 vs 0.13/0.14).
2. **Follow the framework's native vertical slice** (route/command/view -> domain function -> data/state -> test) instead of inventing extra service/repository wrapper layers.
3. **Write the contract or headless test first** (`tower::ServiceExt::oneshot`, `loco_rs::testing`, `#[gpui::test]`, `TestBackend`, headless Bevy `App`).
4. **Run the Compiler-as-Ground-Truth gate after every vertical slice:** execute `cargo fmt --check`, `cargo check --workspace --all-targets`, `cargo clippy --workspace --all-targets -- -D warnings`, and `cargo test --workspace`. Fix errors at the root — never add `#[allow(...)]`, `.unwrap()` or `.expect()` on runtime paths, or `.clone()` spam to silence diagnostics.
5. **Enforce [references/maintainable-rust.md](references/maintainable-rust.md):** zero speculative helpers, zero dead code, concise "why"-only comments, and update `DECISIONS.md` (or the repo's existing ADR convention) only if an architectural contract changes.
6. **Rerun the affected contract/parity tests,** append the gate result to the JSONL stage log (`stage`, `file`, `line`, `error_type`, `status`, `detail`), and add any scenario the tests cannot cover to the **Uncovered Edge Cases — Manual Testing Before Cutover** list.
