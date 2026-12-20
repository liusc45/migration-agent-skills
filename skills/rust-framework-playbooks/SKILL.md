---
name: rust-framework-playbooks
description: >-
  Curated post-migration implementation and day-2 maintenance playbooks for Rust
  frameworks across backend (Axum + SQLx, Loco.rs, Actix Web, Salvo, SeaORM,
  Tonic), desktop GUI (Tauri v2, GPUI, Dioxus, Slint, Iced, egui), and web,
  mobile, TUI, CLI, and games (Leptos, UniFFI, Ratatui, Clap, Bevy). Covers
  framework selection vs pure Rust, adding new features post-migration, testing
  idioms, real production pitfalls, and minimal-surface clean code discipline.
---

# Rust Framework Playbooks — Implementation & Day-2 Maintenance

Migrating a system is only half the job; **maintaining it and shipping new features six months later is the real test**. Use this skill after a target Rust framework has been selected (and the migration plan approved) — or during planning when evaluating whether a framework's day-2 ergonomics fit the upcoming product roadmap.

## 1. Pure Rust vs Framework Decision Gate

Before scaffolding or adding dependencies, verify the target fits **future features**, not just 1:1 translation of legacy code:

| Need / Source Equivalent | Pick This | Why (Day-2 & Roadmap Fit) | Counter-Proposal |
| --- | --- | --- | --- |
| Thin API, webhook, proxy, microservice (Express, FastAPI, Gin, Spring REST) | **Axum + SQLx** | Explicit Tower layers, compile-time or lean runtime SQL, minimal magic, zero lock-in. | **Loco.rs** if auth, mailers, jobs, and CRUD scaffolding will grow fast. |
| Batteries-included SaaS / monolith (Laravel, Rails, Django, full FastAPI CRUD) | **Loco.rs + SeaORM** | Conventions, CLI generators, background workers, mailers, migrations out of the box. | **Axum + SQLx** if the team wants full SQL control and small binary surface. |
| High-throughput HTTP / legacy Actix team | **Actix Web** | Mature actor/worker-per-core model, strong extractor ergonomics. | **Axum** for broader Tokio/Tower ecosystem alignment. |
| OpenAPI-first batteries-included Rust API | **Salvo** | Unified `Handler` + `Depot` + built-in OpenAPI/JWT/CORS hoops. | **Axum + utoipa** for standard Tower middleware reuse. |
| gRPC microservices / internal RPC | **Tonic** | Proto-first codegen over Tower/Hyper; shares middleware with Axum. | **Axum JSON/HTTP** if browser/external clients dominate. |
| Electron / web-team desktop (+ iOS/Android) | **Tauri v2** | Keep existing web UI (React/Vue/Svelte), shrink RAM/bundle, Rust backend via typed IPC + ACLs. | **GPUI** or **Slint** if WebView memory/latency is unacceptable. |
| GPU-native desktop (Discord Phoenix / Zed class) | **GPUI** | Direct GPU rendering, zero WebView/HTML overhead, desktop-grade responsiveness. | **Iced** or **Slint** for higher API stability and lower ramp-up. |
| Fullstack / cross-platform UI in pure Rust | **Dioxus** | Single RSX codebase across Desktop, Web, and Mobile with `#[server]` functions. | **Tauri v2** (existing JS/TS UI) or **Leptos** (SSR web-first). |
| Native desktop / embedded UI with strict design spec | **Slint** | Declarative `.slint` UI separated from Rust logic; tiny footprint. *(Check license: GPLv3 / Royalty-Free / Commercial.)* | **Iced** (MIT, pure Rust Elm architecture). |
| Pure-Rust Elm-style desktop app (COSMIC class) | **Iced** | Type-safe State/Message/Update/View; MIT licensed; predictable state flow. | **egui** for internal tools, debuggers, or rapid dashboards. |
| Internal tool, profiler, CAD/inspector overlay | **egui** | Immediate mode; minimal boilerplate to ship interactive panels fast. | **Iced** or **Tauri v2** for consumer-facing polish and accessibility. |
| Reactive SSR web app in Rust | **Leptos** | Fine-grained signals (SolidJS-like), SSR + hydration, typed `#[server]` functions. | **Axum + HTMX/Askama** if WASM bundle size isn't justified. |
| Shared Rust core for native Swift (iOS) / Kotlin (Android) | **UniFFI** | One Rust domain library with generated native bindings; native UI stays native. | **Tauri v2** if one shared UI matters more than native UX. |
| Terminal UI / CLI tool | **Ratatui** / **Clap** | `TestBackend` snapshot testing (Ratatui); derive-based parsing (Clap). | Plain **Clap** CLI if interactive TUI isn't needed. |
| Real-time 2D/3D simulation or game engine | **Bevy** | Ergonomic ECS, modular `Plugin` architecture, headless `App` testing. | Custom loop / **egui** if only 2D canvas rendering is needed. |

## 2. Progressive Reference Index

Open **only** the playbook for the chosen domain plus the maintainability standard:

- **Backend, APIs, Data & RPC:** [references/backend-web.md](references/backend-web.md) — Axum + SQLx, Loco.rs, Actix Web, Salvo, SeaORM, Tonic.
- **Desktop & Native GUI:** [references/desktop-gui.md](references/desktop-gui.md) — Tauri v2, GPUI, Dioxus, Slint, Iced, egui.
- **Web (WASM), Mobile FFI, TUI, CLI & Games:** [references/web-mobile-tui-games.md](references/web-mobile-tui-games.md) — Leptos, UniFFI, Ratatui, Clap, Bevy.
- **Clean Code & Day-2 Documentation Standard (Mandatory):** [references/maintainable-rust.md](references/maintainable-rust.md) — Minimal surface, zero dead code, "why"-only docs, concise ADRs, clippy/test gate.

## 3. Day-2 Feature Addition Protocol

When adding a new feature to a migrated Rust codebase:

1. **Check the pinned crate version in `Cargo.toml`** before writing code (APIs shift between major/minor versions: e.g. Axum 0.7 `/:id` vs 0.8 `/{id}`, Tauri v1 vs v2 capabilities, SeaORM 1.x vs 2.x, Iced 0.13 vs 0.14).
2. **Follow the framework's native vertical slice** (route/command/view -> domain function -> data/state -> test) instead of inventing extra service/repository wrapper layers.
3. **Write the contract or headless test first** (`tower::ServiceExt::oneshot`, `loco_rs::testing`, `#[gpui::test]`, `TestBackend`, headless Bevy `App`).
4. **Enforce [references/maintainable-rust.md](references/maintainable-rust.md):** no speculative helpers, no dead code, concise "why"-only comments, and update `DECISIONS.md` only if an architectural contract changes.
