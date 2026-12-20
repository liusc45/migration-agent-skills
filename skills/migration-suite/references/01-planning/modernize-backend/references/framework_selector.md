# Framework Selector & Mandatory Counter-Proposal

Never recommend only a target language ("rewrite in Rust" or "move to Go"). After completing the initial inventory and baseline, you **must**:

1. Recommend a **concrete target framework and core stack** tailored to the workload, team, and operational constraints.
2. Present **at least one genuine counter-proposal** (a different framework, a different language, or an optimize-in-place / strangler-fig path) with honest trade-offs in operational complexity, delivery time, team ramp-up, and risk.

## Workload-to-Framework Decision Matrix

| Workload / Use Case | Primary Options | Strong Counter-Proposal | Key Trade-Offs |
| --- | --- | --- | --- |
| **SaaS / full-stack web app** | **Rust `Loco.rs`** (Rails/Laravel-like conventions on Axum + SeaORM + jobs/CLI) or **Go `Chi + sqlc + River`** (minimalist HTTP, compile-time SQL, Postgres-backed queues) | **Rust `Axum + SQLx + Tower`** (full explicit control, no ORM magic) **or Optimize in place** (e.g. Laravel Octane/FrankenPHP, Django async + Redis/DB tuning) | `Loco.rs` speeds up CRUD/SaaS parity; `Chi + sqlc + River` minimizes onboarding time and ops surface; optimizing in place often yields 3-10x gains at <20% of rewrite cost. |
| **High-throughput API / proxy / gateway** | **Rust `Axum + Tower`** (APIs) or **`Pingora`** (L4/L7 proxy/gateway) or **`Actix-web`** | **Go `net/http` (Go 1.22+ ServeMux) + `pgx`** (or `Chi`) | Rust wins on tail latency (p99/p999 without GC pauses) and memory density; Go wins on iteration speed and simpler async debugging when p99 GC pauses are within SLO. |
| **Hot-path / compute-heavy extraction** | **In-process native extension:** `PyO3` (Python -> Rust), `napi-rs` (Node -> Rust), or PHP FFI | **Isolated gRPC / HTTP sidecar** (Rust `tonic`/`axum` or Go `net/http`/`connect-go`) | In-process FFI avoids network serialization and deploy sprawl, but couples build/packaging and crash domains; a sidecar isolates failures and scales independently at the cost of a network hop. |
| **CLIs / developer tooling / cloud-native** | **Go `Cobra`** (fast cross-compilation, single static binary, K8s/cloud SDK ecosystem) | **Rust `Clap`** (strict typed parsing, tiny memory footprint, zero-GC startup) | Pick Go when integrating with Docker/K8s/Terraform ecosystems or prioritizing fast team iteration; pick Rust for latency-sensitive local tools, binary size/memory limits, or complex parsers. |
| **Data pipelines / streaming / workers** | **Rust `Tokio` + `Arrow` / `Polars` / `DataFusion`** (CPU/memory-bound transforms) | **Go worker pools + `River` (Postgres) or `Asynq` (Redis)** (I/O-bound orchestration & job queues) | Rust + Arrow/Polars dominates columnar/CPU-heavy transforms; Go + River/Asynq is far simpler to operate for transactional business workflows and webhook/notification fan-out. |
| **Desktop app (existing web frontend / Electron migration)** | **Rust `Tauri v2`** (reuses React/Vue/Svelte frontend, Rust backend & typed IPC, tiny binary/RAM) or **Go `Wails`** (same WebView model with Go backend). **Dioxus Desktop / Fullstack** ([dioxuslabs.com](https://dioxuslabs.com/), stable **0.7.0**) when the UI will be rewritten anyway and the goal is **one Rust codebase** for desktop (system WebView via `wry`), web (WASM / SSR), and mobile (iOS/Android), with React-like RSX, fullstack server functions on **Axum**, and the `dx` CLI with experimental Subsecond Rust hot-patching | **Keep Electron + Rust `napi-rs` hot-paths** (when Chromium API parity, DevTools, or complex browser extensions are critical) **or Native Rust GUI (`iced` / `Slint`)** when WebView cross-OS drift is unacceptable | Tauri/Wails keep an existing JS/TS frontend and migrate incrementally; Dioxus removes the JS/TS pipeline and dual-language IPC glue but means rewriting the UI in Rust RSX and gives up the npm library ecosystem. Tauri/Wails/Dioxus Desktop cut installer size and RAM by using the OS WebView, but inherit engine differences (WebView2 vs WKWebView vs WebKitGTK); Electron keeps one Chromium everywhere at the cost of bundle size and memory; a native GUI removes WebView drift but means rewriting the UI. See [desktop_migration.md](desktop_migration.md). |
| **Desktop app (pure native / GPU-accelerated / zero-WebView)** | **Tier 1 (production-ready Rust):** **`egui`** (immediate-mode; tools, debuggers, telemetry dashboards, 3D/game tooling — weaker accessibility and OS-native look), **`iced`** (Elm-inspired retained-mode; general-purpose cross-platform desktop apps, proven in COSMIC), **`Slint`** (declarative `.slint` UI; polished desktop & embedded — **license review required:** GPLv3 vs commercial/royalty-free). **Tier 2 (emerging high-performance):** **`GPUI`** (Zed's GPU-accelerated UI for ultra-low-latency editors/complex workspaces; younger external ecosystem & API churn), **`Dioxus Native`** (React-like RSX painted on the GPU by **Blitz**, a WGPU-based HTML/CSS renderer with no WebView; introduced in Dioxus 0.7 — Dioxus itself calls Blitz "still very young" and "a work in progress" with incomplete CSS support, so prefer Dioxus Desktop WebView for production business apps until a spike proves parity) | **Rust `Tauri v2`** or **Go `Wails`** (WebView shell) when the UI is already web or the team is web-first; **Keep / optimize the existing toolkit** (Electron, Qt, WPF, JavaFX) when risk outweighs gains | Pick Tier 1 for production desktop migrations; treat Tier 2 as viable only after a spike. **Experimental — avoid for critical production migrations** (high ecosystem/maintenance risk unless prototyping): `Freya`, `Floem`, `Vizia`, `Zgui`. Verify current crate maturity, API stability, and licensing before locking a target. See [desktop_migration.md](desktop_migration.md). |

**Cross-platform fullstack Rust UI (Dioxus):** one Rust codebase targets desktop, web (WASM/SSR), and mobile (iOS/Android). Use **Dioxus Desktop / WebView** mode for production; treat **Dioxus Native (Blitz)** as Tier 2 until verified. Choose Dioxus over Tauri v2 when the team wants 100% Rust and shared types/server functions across platforms; choose Tauri v2 (or Wails for a Go backend) when a large, proven JS/TS frontend should be kept. See the Dioxus deep-dive in [desktop_migration.md](desktop_migration.md).

## Selection Criteria (Weight Before Recommending)

Evaluate each candidate against observed facts from the inventory:

1. **Bottleneck type:** Is the real bottleneck DB queries/N+1, external I/O, CPU serialization, or memory density? (If it is DB queries, changing language alone will not fix it.)
2. **Team fluency & hiring:** How many weeks of ramp-up does the team need to own production incidents in the target stack?
3. **Ecosystem parity:** Does the target have mature libraries for the system's critical integrations (auth/OAuth, PDF, payments, queues, observability)?
4. **Operational surface:** Single binary + Postgres vs extra brokers, sidecars, or build toolchains.
5. **Reversibility:** Can you ship component-by-component behind a strangler-fig boundary, or does the choice force a big-bang cutover?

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
