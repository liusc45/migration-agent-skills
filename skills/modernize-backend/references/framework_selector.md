# Framework Selector & Mandatory Counter-Proposal

Never recommend only a target language ("rewrite in Rust" or "move to Go"). After completing the initial inventory and baseline, you **must**:

1. Recommend a **concrete target framework and core stack** tailored to the workload, team, and operational constraints.
2. Present **at least one genuine counter-proposal** (a different framework, a different language, or an optimize-in-place / strangler-fig path) with honest trade-offs in operational complexity, delivery time, team ramp-up, and risk.

## Workload-to-Framework Decision Matrix

| Workload / Use Case | Primary Options | Strong Counter-Proposal | Key Trade-Offs |
| --- | --- | --- | --- |
| **SaaS / full-stack web app** | **Rust `Loco.rs`** (Rails/Laravel-like conventions on Axum + SeaORM + jobs/CLI) or **Go `Chi + sqlc + River`** (minimalist HTTP, compile-time SQL, Postgres-backed queues) | **Rust `Axum + SQLx + Tower`** (full explicit control, no ORM magic) **or Optimize in place** (e.g. Laravel Octane/FrankenPHP, Django async + Redis/DB tuning) | `Loco.rs` speeds up CRUD/SaaS parity; `Chi + sqlc + River` minimizes onboarding time and ops surface; optimizing in place often yields 3-10x gains at <20% of rewrite cost. |
| **High-throughput API / proxy / gateway** | **Rust `Axum + Tower`** (APIs) or **`Pingora`** (L4/L7 proxy/gateway) or **`Actix-web`** | **Go `net/http` (Go 1.22+ ServeMux) + `pgx`** (or `Chi`); ergonomic Rust alternatives **`Poem`**, **`Salvo`**, **`Rocket`** | Rust wins on tail latency (p99/p999 without GC pauses) and memory density; Go wins on iteration speed and simpler async debugging when p99 GC pauses are within SLO. See "Rust backend, data-layer & web UI options" below. |
| **Hot-path / compute-heavy extraction** | **In-process native extension:** `PyO3` (Python -> Rust), `napi-rs` (Node -> Rust), or PHP FFI | **Isolated gRPC / HTTP sidecar** (Rust `tonic`/`axum` or Go `net/http`/`connect-go`) | In-process FFI avoids network serialization and deploy sprawl, but couples build/packaging and crash domains; a sidecar isolates failures and scales independently at the cost of a network hop. |
| **CLIs / developer tooling / cloud-native** | **Go `Cobra`** (fast cross-compilation, single static binary, K8s/cloud SDK ecosystem) | **Rust `Clap`** (strict typed parsing, tiny memory footprint, zero-GC startup); add **`Ratatui`** when the tool needs an interactive terminal UI (dashboards, pickers, live logs) | Pick Go when integrating with Docker/K8s/Terraform ecosystems or prioritizing fast team iteration; pick Rust for latency-sensitive local tools, binary size/memory limits, or complex parsers. |
| **Data pipelines / streaming / workers** | **Rust `Tokio` + `Arrow` / `Polars` / `DataFusion`** (CPU/memory-bound transforms) | **Go worker pools + `River` (Postgres) or `Asynq` (Redis)** (I/O-bound orchestration & job queues) | Rust + Arrow/Polars dominates columnar/CPU-heavy transforms; Go + River/Asynq is far simpler to operate for transactional business workflows and webhook/notification fan-out. |
| **Desktop app (existing web frontend / Electron migration)** | **Rust `Tauri v2`** ([v2.tauri.app](https://v2.tauri.app/); reuses React/Vue/Svelte/vanilla frontend, Rust backend, typed IPC commands + channels/events, capability-based ACL, desktop + iOS/Android from one project, tiny binary/RAM) or **Go `Wails`** (same WebView model with Go backend). **Dioxus Desktop / Fullstack** ([dioxuslabs.com](https://dioxuslabs.com/), stable **0.7.0**) when the UI will be rewritten anyway and the goal is **one Rust codebase** for desktop (system WebView via `wry`), web (WASM / SSR), and mobile (iOS/Android), with React-like RSX, fullstack server functions on **Axum**, and the `dx` CLI with experimental Subsecond Rust hot-patching | **Keep Electron + Rust `napi-rs` hot-paths** (when Chromium API parity, DevTools, or complex browser extensions are critical); **`GPUI`** ([gpui.rs](https://gpui.rs/)) when the UI is rewritten anyway and WebView drift or frame latency is the core pain; **Native Rust GUI (`iced` / `Slint`)** when WebView cross-OS drift is unacceptable | Tauri/Wails keep an existing JS/TS frontend and migrate incrementally; Dioxus removes the JS/TS pipeline and dual-language IPC glue but means rewriting the UI in Rust RSX and gives up the npm library ecosystem. Tauri/Wails/Dioxus Desktop cut installer size and RAM by using the OS WebView, but inherit engine differences (WebView2 vs WKWebView vs WebKitGTK); Electron keeps one Chromium everywhere at the cost of bundle size and memory; a native or GPU-rendered GUI removes WebView drift but means rewriting the UI. See the Tauri v2 and GPUI deep-dives in [desktop_migration.md](desktop_migration.md). |
| **Desktop app (pure native / GPU-accelerated / zero-WebView)** | **Tier 1 (production-ready Rust):** **`egui`** (immediate-mode; tools, debuggers, telemetry dashboards, 3D/game tooling — weaker accessibility and OS-native look), **`iced`** (Elm-inspired retained-mode; general-purpose cross-platform desktop apps, proven in COSMIC), **`Slint`** (declarative `.slint` UI; polished desktop & embedded — **license review required:** GPLv3 vs commercial/royalty-free). **Tier 2 (high-performance, still maturing):** **`GPUI`** ([gpui.rs](https://gpui.rs/), [`gpui` on crates.io](https://crates.io/crates/gpui); Zed's hybrid immediate/retained-mode GPU-accelerated UI, now in its own Apache-2.0 repository; production-proven in **Zed**, **Delta**, and — in early access since Dec 2026 — **Discord Phoenix**, which replaces Electron on Windows/macOS/Linux with GPUI and pairs a shared Rust core with native iOS/Android UI. Still **pre-1.0 with breaking API changes** and a young third-party widget ecosystem; accessibility goes through **AccessKit** and must be validated with real screen readers), **`Dioxus Native`** (React-like RSX painted on the GPU by **Blitz**, a WGPU-based HTML/CSS renderer with no WebView; introduced in Dioxus 0.7 — Dioxus itself calls Blitz "still very young" and "a work in progress" with incomplete CSS support, so prefer Dioxus Desktop WebView for production business apps until a spike proves parity) | **Rust `Tauri v2`** ([v2.tauri.app](https://v2.tauri.app/)) or **Go `Wails`** (WebView shell) when the UI is already web or the team is web-first; **Keep / optimize the existing toolkit** (Electron, Qt, WPF, JavaFX) when risk outweighs gains | Pick Tier 1 for general production desktop migrations. Choose **GPUI** when the product is a dense, latency-sensitive workspace (editor, chat client, IDE-like tool) and the team can absorb pre-1.0 API churn, build its own widgets/design system, and fund accessibility testing. **Experimental — avoid for critical production migrations** (high ecosystem/maintenance risk unless prototyping): `Freya`, `Floem`, `Vizia`, `Zgui`. Verify current crate maturity, API stability, and licensing before locking a target. See [desktop_migration.md](desktop_migration.md). |
| **Web frontend / fullstack in Rust (WASM + SSR)** | **`Leptos`** (fine-grained reactivity with signals, SSR + hydration, server functions; SolidJS-like mental model) | **`Dioxus`** (React-like RSX; same code also targets desktop/mobile) or **`Yew`** (component-based WASM SPA; older, smaller momentum — check maintenance before adopting); **or keep the existing JS/TS frontend** (React/Vue/Svelte) | Rust WASM frontends share types with the backend and avoid a JS build split, but ship a larger WASM payload than a small JS bundle, have a smaller component/library ecosystem, and need Rust-fluent frontend developers. Counter-proposal: keep the JS/TS UI and only migrate the backend. |
| **Mobile app with shared Rust core** | **`UniFFI`** (Mozilla; generates Swift/Kotlin bindings from a Rust crate so iOS/Android keep native UI over one shared core — the Discord Phoenix pattern) | **`Tauri v2` Mobile** (WebView UI, Swift/Kotlin plugins) or **Dioxus Mobile**; **or keep React Native / Flutter / native** apps and share only a Rust library via FFI | UniFFI keeps platform-native look, accessibility, and OS APIs at the cost of two UI codebases; WebView/Rust UI frameworks share the UI code but inherit WebView or Rust-UI maturity limits. |
| **Games / 3D / real-time visual engines** | **`Bevy`** (ECS-based engine; data-driven, fast iteration) | **`Fyrox`** (scene-graph engine with editor); **or keep Unity / Unreal / Godot** | Out of scope for typical backend/business migrations; list only for completeness. Bevy is pre-1.0 with frequent breaking releases; engine migrations are large rewrites, so "keep and optimize" is usually the honest counter-proposal. |

**Cross-platform fullstack Rust UI (Dioxus):** one Rust codebase targets desktop, web (WASM/SSR), and mobile (iOS/Android). Use **Dioxus Desktop / WebView** mode for production; treat **Dioxus Native (Blitz)** as Tier 2 until verified. Choose Dioxus over Tauri v2 when the team wants 100% Rust and shared types/server functions across platforms; choose Tauri v2 (or Wails for a Go backend) when a large, proven JS/TS frontend should be kept. See the Dioxus deep-dive in [desktop_migration.md](desktop_migration.md).

**GPU-rendered Rust UI (GPUI):** choose GPUI over Tauri v2 when there is no JS/TS frontend worth keeping (or the UI is being redesigned anyway) and the priority is frame latency, memory, and identical rendering on every desktop OS without WebView drift. Choose Tauri v2 when an existing web frontend, npm libraries, and web accessibility semantics should be reused. See the GPUI deep-dive in [desktop_migration.md](desktop_migration.md).

## Rust Backend, Data-Layer & Web UI Options (Quick Reference)

Use this table to name a concrete stack inside the recommendation and its counter-proposal. Versions were checked on crates.io on Dec 20, 2026; re-check before locking a target.

| Layer | Option | Best fit | Trade-offs / caveats |
| --- | --- | --- | --- |
| **HTTP backend** | **`Axum`** (+ `Tower`) | Default for explicit, composable APIs; Tokio ecosystem standard | Minimal by design: you assemble middleware, validation, and OpenAPI yourself. |
| **HTTP backend** | **`Actix-web`** | High-throughput services; mature middleware set | Its own actor heritage and conventions; smaller mindshare than Axum today. |
| **HTTP backend** | **`Loco.rs`** | SaaS/CRUD with Rails/Laravel-style conventions (Axum + SeaORM + jobs + CLI) | Convention layer on top of Axum/SeaORM; less control over internals. |
| **HTTP backend** | **`Poem`** | API-first services that want **OpenAPI** generated from code | Smaller community; verify crate activity (latest release on crates.io was from 2025) before adopting. |
| **HTTP backend** | **`Salvo`** | Batteries-included ergonomic APIs (routing, extractors, OpenAPI) | Smaller ecosystem than Axum/Actix. |
| **HTTP backend** | **`Rocket`** | Ergonomic, macro-driven APIs and prototypes | Historically slower release cadence; check async/runtime and version status. |
| **HTTP backend** | **`tonic`** | gRPC microservices | Protobuf contracts required; not for browser-facing REST without a gateway. |
| **Data layer** | **`SQLx`** | Hand-written SQL checked at compile time; thin mapping | You write SQL and migrations; no ORM relations or change tracking. |
| **Data layer** | **`SeaORM`** | Async ORM with entities, relations, and migrations (used by `Loco.rs`) | ORM abstraction cost and generated entities; less direct SQL control. |
| **Data layer** | **`Diesel`** | Strongly typed query builder/ORM; synchronous core (async via `diesel-async`) | DSL learning curve; async story is an add-on rather than native. |
| **Web UI (WASM)** | **`Leptos`**, **`Dioxus`**, **`Yew`** | Rust fullstack / SPA frontends | See the web frontend row above. |
| **CLI / TUI** | **`Clap`** (CLI parsing), **`Ratatui`** (terminal UI) | Command-line tools and interactive terminal dashboards | TUI is not a GUI replacement for end users expecting windows. |
| **Shared mobile core** | **`UniFFI`** | One Rust core with native Swift/Kotlin UI | Two native UI codebases to maintain. |
| **Games / 3D** | **`Bevy`**, **`Fyrox`** | Real-time 2D/3D and simulations | Not backend stacks; see games row above. |

Every row still requires the mandatory counter-proposal below: an alternative framework, another language, or optimize-in-place.

## Selection Criteria (Weight Before Recommending)

Evaluate each candidate against observed facts from the inventory:

1. **Bottleneck type:** Is the real bottleneck DB queries/N+1, external I/O, CPU serialization, or memory density? (If it is DB queries, changing language alone will not fix it.)
2. **Team fluency & hiring:** How many weeks of ramp-up does the team need to own production incidents in the target stack?
3. **Ecosystem parity:** Does the target have mature libraries for the system's critical integrations (auth/OAuth, PDF, payments, queues, observability)?
4. **Operational surface:** Single binary + Postgres vs extra brokers, sidecars, or build toolchains.
5. **Reversibility:** Can you ship component-by-component behind a strangler-fig boundary, or does the choice force a big-bang cutover?
6. **Pure Rust vs equivalent framework:** Decide explicitly between thin/explicit Rust (`Axum + SQLx`) and a batteries-included equivalent (`Loco.rs`, `Tauri v2`, `GPUI`, etc.) based on source equivalence and team velocity.
7. **Future roadmap & day-2 maintenance:** Choose the stack for the **next 12–24 months of new features** and day-2 maintainability, not just a 1:1 copy of legacy endpoints. Once approved, follow `rust-framework-playbooks` (Layer 6) for framework-specific feature-addition idioms and minimal-surface clean code.

## Mandatory Counter-Proposal Template

Include this block in every migration plan before the plan-validation gate:

```markdown
### Target Stack Recommendation vs Counter-Proposal

- **Recommended target:** <Language + Concrete Framework + Data/Queue layer>
  - **Why it fits this workload:** <Tie directly to inventory/baseline evidence>
  - **Estimated effort & ramp-up:** <Relative time, team learning curve>
  - **Operational complexity & risk:** <Deployments, observability, failure modes>

- **Counter-proposal A (alternative target or lighter stack):** <Concrete alternative>
  - **Trade-offs vs recommendation:** <What gets faster/simpler vs what you give up>
  - **Choose this instead if:** <Explicit condition that flips the decision>

- **Counter-proposal B (optimize in place / hybrid strangler-fig):** <Concrete non-rewrite or partial path>
  - **Trade-offs vs recommendation:** <Cost, ceiling, time to value>
  - **Choose this instead if:** <Explicit condition that flips the decision>
```

Do not present a strawman counter-proposal. Every counter-proposal must be a viable engineering option that a competent architect could defend.
