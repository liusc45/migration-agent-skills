# Framework Selector & Mandatory Counter-Proposal

Never recommend only a target language ("rewrite in Rust" or "move to Go"). After completing the initial inventory and baseline, you **must**:

1. Recommend a **concrete target framework and core stack** tailored to the workload, team, and operational constraints.
2. Present **a viable alternative stack and an in-place or incremental counter-proposal** (a different framework, a different language, or an optimize-in-place / strangler-fig path) with honest trade-offs in operational complexity, delivery time, team ramp-up, and risk.

For a non-application migration compare concrete platform, schema or pipeline alternatives using the same criteria. Mark irrelevant framework choices inapplicable. If the roadmap is missing, label 2–3 scenarios as hypotheses and state what would change the decision.

## Workload-to-Framework Decision Matrix

| Workload / Use Case | Primary Options | Strong Counter-Proposal | Key Trade-Offs |
| --- | --- | --- | --- |
| **SaaS / full-stack web app** | **Rust `Loco.rs`** (Rails/Laravel-like conventions on Axum + SeaORM + jobs/CLI) or **Go `Chi + sqlc + River`** (minimalist HTTP, compile-time SQL, Postgres-backed queues) | **Rust `Axum + SQLx + Tower`** (full explicit control, no ORM magic) **or Optimize in place** (e.g. Laravel Octane/FrankenPHP, Django async + Redis/DB tuning) | `Loco.rs` speeds up CRUD/SaaS parity; `Chi + sqlc + River` minimizes onboarding time and ops surface; optimizing in place often yields 3-10x gains at <20% of rewrite cost. |
| **High-throughput API / proxy / gateway** | **Rust `Axum + Tower`** (APIs) or **`Pingora`** (L4/L7 proxy/gateway) or **`Actix-web`** | **Go `net/http` (Go 1.22+ ServeMux) + `pgx`** (or `Chi`); ergonomic Rust alternatives **`Poem`**, **`Salvo`**, **`Rocket`** | Rust wins on tail latency (p99/p999 without GC pauses) and memory density; Go wins on iteration speed and simpler async debugging when p99 GC pauses are within SLO. See "Rust backend, data-layer & web UI options" below. |
| **Hot-path / compute-heavy extraction** | **In-process native extension:** `PyO3` (Python -> Rust), `napi-rs` (Node -> Rust), or PHP FFI | **Isolated gRPC / HTTP sidecar** (Rust `tonic`/`axum` or Go `net/http`/`connect-go`) | In-process FFI avoids network serialization and deploy sprawl, but couples build/packaging and crash domains; a sidecar isolates failures and scales independently at the cost of a network hop. |
| **CLIs / developer tooling / cloud-native** | **Go `Cobra`** (fast cross-compilation, single static binary, K8s/cloud SDK ecosystem) | **Rust `Clap`** (strict typed parsing, tiny memory footprint, zero-GC startup); add **`Ratatui`** when the tool needs an interactive terminal UI (dashboards, pickers, live logs) | Pick Go when integrating with Docker/K8s/Terraform ecosystems or prioritizing fast team iteration; pick Rust for latency-sensitive local tools, binary size/memory limits, or complex parsers. |
| **Data pipelines / streaming / workers** | **Rust `Tokio` + `Arrow` / `Polars` / `DataFusion`** (CPU/memory-bound transforms) | **Go worker pools + `River` (Postgres) or `Asynq` (Redis)** (I/O-bound orchestration & job queues) | Rust + Arrow/Polars dominates columnar/CPU-heavy transforms; Go + River/Asynq is far simpler to operate for transactional business workflows and webhook/notification fan-out. |
| **Desktop app (existing web frontend / Electron migration)** | **Rust `Tauri v2`** ([v2.tauri.app](https://v2.tauri.app/); reuses React/Vue/Svelte/vanilla frontend, Rust backend, typed IPC + capability ACL, desktop + mobile) or **Go `Wails`** (OS WebView + Go backend). **`Dioxus` Desktop/Fullstack** when rewriting the UI into 100% Rust across desktop, web, and mobile. | **Keep Electron + Rust `napi-rs` hot-paths** (when Chromium parity, extensions, or DevTools are critical); **`GPUI`** or **Tier 1 native Rust GUI (`iced`/`Slint`)** when WebView drift or frame latency is the core pain; **`Rune`** (native Rust GPU UI, also WebAssembly/WebGPU) when the UI is rewritten anyway and must also run in the browser. | Tauri/Wails can reuse a JS/TS frontend. Measure RSS and bundle size per OS; Dioxus removes JS/TS build & IPC glue at the cost of rewriting the UI in RSX. All WebView shells inherit OS engine drift (WebView2 vs WKWebView vs WebKitGTK). See [desktop_migration.md](desktop_migration.md) for architecture, IPC, and OS matrix details. |
| **Desktop app (pure native / GPU-accelerated / zero-WebView)** | **Tier 1 (production-ready):** **`egui`** (immediate-mode tools/dashboards), **`iced`** (Elm-style retained-mode apps), **`Slint`** (declarative `.slint` desktop/embedded; **license review:** GPLv3 vs commercial/royalty-free). **Tier 2 (maturing, pre-1.0):** **`GPUI`** ([gpui.rs](https://gpui.rs/); GPU-accelerated dense workspaces, breaking API churn, AccessKit testing required), **`Dioxus Native` (Blitz)** (experimental WGPU renderer; verify CSS parity before production). **Pre-release:** **`Rune`** ([anomalyco/rune](https://github.com/anomalyco/rune); standalone MIT native GPU UI, git-pinned; Metal / DX12 / Vulkan + CPU fallback, WebAssembly + WebGPU on the web; OpenCode Desktop v2.6.0). | **Rust `Tauri v2`** or **Go `Wails`** (when a web UI is reusable or team is web-first); **Keep / optimize existing toolkit** (Electron, Qt, WPF, JavaFX) when rewrite risk outweighs gains. | Pick Tier 1 for general production desktop migrations. Pick GPUI only for latency-sensitive dense workspaces whose team can absorb pre-1.0 churn and fund accessibility testing. **Avoid for critical production:** `Freya`, `Floem`, `Vizia`, `Zgui` (prototypes only). Verify current maturity and license on crates.io before locking. See [desktop_migration.md](desktop_migration.md). |
| **Web frontend / fullstack in Rust (WASM + SSR)** | **`Leptos`** (fine-grained reactivity with signals, SSR + hydration, server functions; SolidJS-like mental model) | **`Dioxus`** (React-like RSX; same code also targets desktop/mobile) or **`Yew`** (component-based WASM SPA; older, smaller momentum — check maintenance before adopting); **or keep the existing JS/TS frontend** (React/Vue/Svelte) | Rust WASM frontends share types with the backend and avoid a JS build split, but ship a larger WASM payload than a small JS bundle, have a smaller component/library ecosystem, and need Rust-fluent frontend developers. Counter-proposal: keep the JS/TS UI and only migrate the backend. |
| **Mobile app with shared Rust core** | **`UniFFI`** (Mozilla; generates Swift/Kotlin bindings from a Rust crate so iOS/Android keep native UI over one shared core — the Discord Phoenix pattern) | **`Tauri v2` Mobile** (WebView UI, Swift/Kotlin plugins) or **Dioxus Mobile**; **or keep React Native / Flutter / native** apps and share only a Rust library via FFI | UniFFI keeps platform-native look, accessibility, and OS APIs at the cost of two UI codebases; WebView/Rust UI frameworks share the UI code but inherit WebView or Rust-UI maturity limits. |
| **Games / 3D / real-time visual engines** | **`Bevy`** (ECS-based engine; data-driven, fast iteration) | **`Fyrox`** (scene-graph engine with editor); **or keep Unity / Unreal / Godot** | Out of scope for typical backend/business migrations; list only for completeness. Bevy is pre-1.0 with frequent breaking releases; engine migrations are large rewrites, so "keep and optimize" is usually the honest counter-proposal. |

**Cross-platform fullstack Rust UI (Dioxus):** one Rust codebase targets desktop, web (WASM/SSR), and mobile (iOS/Android). Use **Dioxus Desktop / WebView** mode for production; treat **Dioxus Native (Blitz)** as Tier 2 until verified. Choose Dioxus over Tauri v2 when the team wants 100% Rust and shared types/server functions across platforms; choose Tauri v2 (or Wails for a Go backend) when a large, proven JS/TS frontend should be kept. See the Dioxus deep-dive in [desktop_migration.md](desktop_migration.md).

**GPU-rendered Rust UI (GPUI):** choose GPUI over Tauri v2 when there is no JS/TS frontend worth keeping (or the UI is being redesigned anyway) and the priority is frame latency, memory, and identical rendering on every desktop OS without WebView drift. Choose Tauri v2 when an existing web frontend, npm libraries, and web accessibility semantics should be reused. Tauri v2 + Vite+ (`vp`) + Bun is the default desktop target; GPUI is the advanced option for extreme performance (see the GPUI deep-dive in [desktop_migration.md](desktop_migration.md)).

**Native Rust GPU UI (Rune):** Rune is a standalone, open-source (MIT) GPU-rendered Rust UI framework, pre-release and pinned by git revision, not only internal to OpenCode. It renders with Metal / DX12 / Vulkan plus a CPU fallback and compiles the same UI to WebAssembly + WebGPU for the browser. OpenCode Desktop moved Tauri 2 + SolidJS -> Electron + SolidJS (Apr 2026) -> native Rust on Rune (v2.6.0, Dec 17, 2026), with the built-in browser in an on-demand CEF sidecar. Consider Rune only when the UI is rewritten anyway and one Rust UI must serve native desktop and web; otherwise prefer Tauri v2 + Vite+ (`vp`) + Bun, or a standalone native framework (GPUI, Slint, Iced, egui). Keep Electron when Chromium parity or Node in the main process is required. See the Rune deep-dive in [desktop_migration.md](desktop_migration.md).

## Rust Backend, Data-Layer & Web UI Options (Quick Reference)

Use this table to name a concrete stack inside the recommendation and its counter-proposal. **Verify current crate version, MSRV, feature flags, and license in `Cargo.toml` / crates.io before locking a target.**

| Layer | Option | Best fit | Trade-offs / caveats |
| --- | --- | --- | --- |
| **HTTP backend** | **`Axum`** (+ `Tower`) | Default for explicit, composable APIs; Tokio ecosystem standard | Minimal by design: you assemble middleware, validation, and OpenAPI yourself. |
| **HTTP backend** | **`Actix-web`** | High-throughput services; mature middleware set | Its own actor heritage and conventions; smaller mindshare than Axum today. |
| **HTTP backend** | **`Loco.rs`** | SaaS/CRUD with Rails/Laravel-style conventions (Axum + SeaORM + jobs + CLI) | Convention layer on top of Axum/SeaORM; less control over internals. |
| **HTTP backend** | **`Poem`** | API-first services that want **OpenAPI** generated from code | Smaller community; verify crate release cadence on crates.io before adopting. |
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
  - **Pure/thin vs batteries-included rationale:** <Explicitly compare thin/explicit stack (e.g. `Axum + SQLx`) vs batteries-included equivalent (e.g. `Loco.rs`, `Tauri v2`, `GPUI`) for this source system>
  - **12–24 month future roadmap & Day-2 maintenance fit:** <Name 2–3 planned features and how the chosen stack supports them cleanly without fighting the framework>
  - **Compiler/tooling & team ramp-up reality:** <Compile times, CI/offline SQL cache, team learning curve, hiring pool>
  - **Operational complexity & risk:** <Deployments, observability, failure modes>

- **Counter-proposal A (alternative target or lighter stack):** <Concrete alternative>
  - **Trade-offs vs recommendation:** <What gets faster/simpler vs what you give up>
  - **Choose this instead if:** <Explicit condition that flips the decision>

- **Counter-proposal B (optimize in place / hybrid strangler-fig):** <Concrete non-rewrite or partial path>
  - **Trade-offs vs recommendation:** <Cost, ceiling, time to value>
  - **Choose this instead if:** <Explicit condition that flips the decision>
```

Do not present a strawman counter-proposal. Every counter-proposal must be a viable engineering option that a competent architect could defend.

**Ordering rule (Rule 2).** Never put a full migration or rewrite (for example to Tauri v2 or Rust) as the recommended Option 1 when no real measured metrics justify it. Evaluate first whether optimizing or fixing the current stack in place solves the measured pain; a full migration becomes Option 1 only when baseline metrics show the in-place path cannot meet the target.
