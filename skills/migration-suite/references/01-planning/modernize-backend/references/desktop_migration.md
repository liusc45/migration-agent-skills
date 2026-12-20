# Desktop Application Migration Playbook (Electron / Qt / WPF / WinForms / JavaFX / Swing / Tk -> Tauri v2, Wails, or Native Rust GUI)

Use this guide when evaluating or planning a migration of a **desktop application** to **Tauri v2 (Rust)**, **Wails (Go)**, a **single-codebase Rust UI** (**Dioxus** Desktop / Fullstack, with Web, Mobile, and SSR targets), or a **native Rust GUI** (`egui`, `iced`, `Slint`, `GPUI`, `Dioxus Native`), or when deciding to keep the current shell and only extract hot paths. Desktop migrations are non-1:1: the UI toolkit, the WebView engine, the IPC bridge, OS integrations, and the update/signing pipeline all change together.

## Step 1: Always Evaluate All Paths (Mandatory Counter-Proposal)

Pick the target from [framework_selector.md](framework_selector.md) (desktop rows) and compare at least these paths against the Stage 0 desktop baseline:

### Path A: Keep the current shell, extract hot paths (Default Counter-Proposal for Electron)
- **Electron + Rust `napi-rs` native modules:** move CPU-heavy work (parsing, indexing, crypto, media, compression) into a Rust addon; keep Chromium, DevTools, extensions, and the existing updater.
- **Optimize in place:** upgrade Electron, enable sandbox + context isolation, lazy-load windows, trim bundled Chromium/Node work, audit background timers.
- **Choose Path A if:** the app depends on exact Chromium behavior (WebRTC, codecs, extensions, DevTools), the measured pain is one hot path, or signing/updater migration risk outweighs the RAM/bundle savings.

### Path B: WebView shell — Tauri v2 (Rust) or Wails (Go)
- **Rust `Tauri v2`:** reuses the existing React/Vue/Svelte/vanilla frontend; Rust commands replace the Electron main process; typed IPC, capability-based permissions, small installer, low RAM.
- **Go `Wails`:** same OS-WebView model with a Go backend and generated JS/TS bindings; choose when the team iterates faster in Go.
- **Choose Path B if:** there is an existing web frontend, the team is web-first, and WebView differences across OSes are acceptable (or testable) on the supported OS matrix.
- **Dioxus Desktop / Fullstack** (stable 0.7.0): also a system-WebView shell, but the UI is written in Rust RSX instead of JS/TS. Choose it over Tauri v2 when the UI is being rewritten anyway and the same Rust code should also ship to web and mobile (see the Dioxus deep-dive below).

### Path C: Native Rust GUI (no WebView)
- **Tier 1:** `egui` (tools, debuggers, dashboards, 3D tooling), `iced` (general-purpose apps), `Slint` (declarative, polished desktop/embedded; review license).
- **Tier 2:** `GPUI` (GPU-accelerated editors/workspaces), `Dioxus Native` (React-like RSX).
- **Choose Path C if:** WebView cross-OS drift is unacceptable, the app needs tight GPU/frame control, or the source is a native toolkit (Qt, WPF, WinForms, JavaFX, Swing, Tk) with no web frontend to reuse. Budget for rewriting the UI and re-validating accessibility.

## Step 2: Source-to-Target Decision Paths

| Source | Primary target | Counter-proposal | Notes |
| --- | --- | --- | --- |
| **Electron** | **Tauri v2** (frontend reused, Rust backend) | **Electron + `napi-rs`** hot paths; **Wails** if Go team; **`iced`/`Slint`** if WebView drift is unacceptable | Inventory every `ipcMain`/`preload`/`contextBridge` API, Node-only APIs in the renderer, native modules, and Electron-specific APIs (protocol handlers, `BrowserWindow` options, session/partition). |
| **Electron (Go team)** | **Wails** | **Tauri v2**; Electron + `napi-rs` | Same WebView drift analysis as Tauri. |
| **Qt (Widgets/QML)** | **`Slint`** (declarative, closest to QML) or **`iced`** | **Tauri v2 / Wails** if a web UI is acceptable; keep Qt and optimize | Widgets and QML bindings have no 1:1 equivalent; map signals/slots to explicit state/messages. |
| **WPF / WinForms (.NET)** | **`iced`** or **Slint** | **Tauri v2** (web UI) if cross-platform look is fine; keep .NET and modernize (e.g. upgrade runtime) | Data binding, XAML styles, and COM/Win32 interop are gaps; Windows-only apps may not need cross-platform toolkits. |
| **JavaFX / Swing** | **`iced`** or **`egui`** (internal tools) | **Tauri v2 / Wails** | JVM desktop distribution (bundled JRE) vs single native binary is a key baseline metric. |
| **Tk / other scripting GUIs** | **`egui`** (tools) or **`iced`** | **Tauri v2** | Often small apps; compare rewrite cost vs keeping the script runtime. |

## Step 3: Rust Native GUI Maturity Tiers & Adoption Signals

| Tier | Toolkit | Best fit | Caveats |
| --- | --- | --- | --- |
| **Tier 1** | **`egui`** | Tools, debuggers, telemetry dashboards, 3D/game tooling (immediate-mode) | Accessibility and OS-native look/feel are weaker; less ideal for consumer apps with complex accessibility needs. |
| **Tier 1** | **`iced`** | General-purpose cross-platform desktop apps (Elm-inspired retained-mode; proven in COSMIC) | Widget set and platform integrations may need custom work. |
| **Tier 1** | **`Slint`** | Declarative `.slint` UI; polished desktop & embedded | **License review required:** GPLv3 vs commercial/royalty-free options. |
| **Tier 2** | **`GPUI`** | Ultra-low-latency editors and complex workspaces (Zed's GPU-accelerated UI) | Younger external ecosystem and API churn. |
| **Tier 2** | **`Dioxus Native`** | React-like RSX painted on the GPU by Blitz (WGPU), no WebView | New in Dioxus 0.7; Dioxus describes Blitz as very young / work in progress with incomplete CSS support. Verify parity against Dioxus Desktop (WebView) before production. |
| **Experimental** | **`Freya`, `Floem`, `Vizia`, `Zgui`** | Prototypes only | Avoid for critical production migrations (high ecosystem/maintenance risk). |

**Adoption signals:** stable release cadence, maintained platform backends (Windows, macOS, Linux Wayland + X11), accessibility support, text/IME/BiDi quality, packaging examples, and a license compatible with distribution. Always **verify current crate maturity, API stability, and licensing** (crates.io downloads, changelog, license file) before locking a target; tiers shift over time.

## Dioxus Deep-Dive: Single-Codebase Rust (Desktop, Web, Mobile & Fullstack)

Facts below were checked against [dioxuslabs.com](https://dioxuslabs.com/) (stable docs **Dioxus 0.7.0**, the 0.7 release notes, and the Sep 10, 2026 announcement that the Dioxus team joined Cognition while continuing to build Dioxus, Blitz, Taffy, and Subsecond). Re-check the version and Native/Blitz status before locking a target.

### When Dioxus beats Tauri v2
- The team wants **100% Rust**: no JS/TS build pipeline and no dual-language IPC glue between a Rust backend and a JS frontend.
- The product must ship from **one codebase** to **Web (WASM / SSR)**, **Desktop**, and **Mobile (iOS/Android)**, sharing types and **fullstack server functions** (Axum endpoints callable directly from the client).
- The source is a legacy server-rendered or monolith app (e.g. server templates, PHP, Rails views) where the frontend is rewritten anyway, so Rust RSX is not extra UI-rewrite cost.

### When Tauri v2 (or Wails) beats Dioxus
- There is already a **large, battle-tested JS/TS frontend** (React/Vue/Svelte) whose components, npm libraries, and UI tests should be kept.
- You want an **incremental strangler** migration (swap the Electron main process for Tauri commands first) without rewriting the UI layer.
- The team iterates faster in Go: **Wails** gives the same WebView model with a Go backend.

### Renderer choice inside Dioxus
- **WebView renderer (Dioxus Desktop, and the default mobile renderer):** built on `wry`; Dioxus states desktop bundles are typically under 5 MB and mobile gets a robust WebView with CSS animations and transparency. It keeps full HTML/CSS/DOM behavior of the OS WebView, so it is the lowest-risk choice for business apps — but it inherits WebView engine drift across OSes (WebView2 / WKWebView / WebKitGTK), and browser-only APIs such as WebGL/Canvas are not as easy as on the web.
- **Dioxus Native (Blitz):** introduced in Dioxus 0.7 as a WGPU-based HTML/CSS renderer without a WebView; mobile can also render "experimentally with WGPU". Dioxus says Blitz is "still very young", "still considered a work in progress", and does not yet support every CSS feature. Verify CSS/widget parity, accessibility, text/IME quality, and ecosystem maturity on the target OS matrix before locking it for production. The 0.7 desktop guide still describes desktop apps as WebView-rendered.

### Key migration mechanics
- **RSX + Signals:** components are Rust functions returning `Element`, declared with the `rsx!` macro (JSX-like); state uses hooks and signals (`use_signal`), with context, stores, suspense, and resources for async data.
- **Fullstack server functions:** `#[server]` (or `#[get]`/`#[post]`/...) async functions become Axum-compatible HTTP endpoints and are called from the client like normal functions, removing manual IPC/REST boilerplate. Fullstack is built on Axum; customize the router with `dioxus::serve` and `dioxus::server::router`. On desktop/mobile, SSR does not apply and the app must set the backend with `set_server_url`.
- **`dx` CLI, assets & hot-patching:** `dx new`, `dx serve`, and `dx bundle` handle dev and packaging; assets use the `asset!()` macro (manganis) or `Dioxus.toml` bundle resources. Hot-reload covers RSX and assets; **Subsecond Rust hot-patching is experimental** in 0.7 (`dx serve --hotpatch`), only tracks the tip crate, and does not observe changes in workspace dependencies.
- **Platform packaging:** `dx bundle` for web, macOS, Windows, and Linux; configurable iOS/Android builds from `Dioxus.toml` (Android needs the SDK/NDK, iOS needs Xcode). Web WASM builds cannot use crates that need native system calls. Dioxus lists native platform APIs (camera, geolocation, file system, push notifications) as a 0.8 roadmap item, so plan escape hatches (`web-sys`, `jni`, `objc2`) and classify each OS integration as a gap.

### Mandatory counter-proposals & risks
- **Counter-proposal:** Tauri v2 (keep JS/TS UI), Wails (Go backend), Electron + `napi-rs`, or a Tier 1 native GUI (`iced` / `Slint` / `egui`) when WebView drift is unacceptable and HTML/CSS is not required.
- **Compile times & hiring:** Rust frontend iteration depends on compile/link times (hot-patching helps but is experimental), and the pool of Rust UI developers is smaller than the JS/TS pool.
- **npm ecosystem gaps:** charts, rich-text editors, PDF viewers, and similar JS libraries may need JS interop inside the WebView or a Rust crate; inventory them as gaps. Dioxus 0.7 ships first-party Radix-style primitives (28 unstyled accessible components).
- **WebView OS drift:** in WebView mode, test CSS, media, storage, and custom protocols per OS, exactly as for Tauri/Wails.
- **Maintenance signal:** the team joined Cognition in Sep 2026 and says it will keep building Dioxus with a focus on Blitz and Dioxus Native; note this in the risk section without treating it as either a guarantee or a blocker.

## Step 4: Desktop-Specific Baseline Metrics (Stage 0)

Measure the current app on every supported OS before recommending anything:

1. **Cold start time:** launch to first interactive frame (median and p95, warm and cold OS cache).
2. **Memory:** idle RSS and peak RSS with a representative workload (all processes: main, renderers, helpers).
3. **Installer / bundle size:** download size and installed size per OS.
4. **Frame pacing / input latency:** dropped frames during scrolling/typing and input-to-paint latency on key screens.
5. **CPU wakeups when minimized / in tray:** idle wakeups and CPU % while hidden (battery impact).
6. **OS matrix:** Windows, macOS, Linux **Wayland and X11**; record GPU, scaling/HiDPI, and locale coverage.

Record unknowns as `"unknown — measure X"` and measure them. If the baseline shows the pain is one hot path or one OS, Path A may beat a rewrite.

## Step 5: Non-1:1 Desktop Paradigm Gaps (Four-Bucket Planning)

Classify every desktop capability with the four buckets in [paradigm_gap_planning.md](paradigm_gap_planning.md). The common gaps:

### 1. WebView parity drift (Tauri / Wails)
- Engines differ: **WebView2 (Chromium)** on Windows vs **WKWebView (WebKit)** on macOS vs **WebKitGTK** on Linux.
- Check CSS features, WebRTC, media codecs (e.g. proprietary codecs on Linux), local file URLs / custom protocols, storage quotas, and DevTools availability.
- Plan a per-OS UI test matrix; if drift is unacceptable, the counter-proposal is Electron (one Chromium) or a native Rust GUI.

### 2. Typed IPC bridge & capability boundaries
- Replace Electron `ipcMain`/`ipcRenderer`/`preload`/`contextBridge` (or native callbacks) with **Tauri v2 commands + capabilities/permissions** or **Wails bindings**.
- Define a typed contract (arguments, return types, errors) for every command; generate TS types from Rust/Go where possible.
- Grant each window only the capabilities it needs; never expose generic filesystem, shell, or process APIs to the frontend.

### 3. OS integrations
- Tray/menubar, global shortcuts, deep links / custom URL schemes, file associations, native file dialogs, notifications, clipboard, keychain/credential storage, autostart, single-instance, background daemons/helpers.
- **Wayland vs X11 quirks:** tray icons, global shortcuts, window positioning, and screen capture behave differently; test both.
- Each plugin/integration is a separate capability: classify it (direct, redesign, gap, native gain) and name the exit for every gap.

### 4. Distribution & lifecycle
- **Code signing / notarization:** Apple Developer ID + notarization; Windows EV certificate or Azure Trusted Signing.
- **Auto-updater:** signed updates, staged rollout, and rollback to the previous version; plan migration of existing installed users from the old updater.
- **Crash reporting** and logs per OS; keep parity with the current crash pipeline.

## Step 6: Mandatory Security Gate (Before Cutover)

Before cutover, audit the desktop app with the Layer 04 `security-audit` playbooks:

- [`DESKTOP-MOBILE-AND-LOCAL-IPC.md`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/security-audit/DESKTOP-MOBILE-AND-LOCAL-IPC.md) — IPC commands, deep links / protocol handlers, WebView bridges, updaters, privileged helpers, and local daemons.
- [`CLIENT-SIDE.md`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/security-audit/CLIENT-SIDE.md) — browser-side behavior inside WebView apps (DOM sinks, `postMessage`, origins, storage).
- [`SUPPLY-CHAIN-AND-RELEASE.md`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/security-audit/SUPPLY-CHAIN-AND-RELEASE.md) — update authenticity and release pipeline.

Inside `migration-suite`, these live under `references/04-verification-and-security/security-audit/`.

## Step 7: Strangler-Fig / Incremental Desktop Migration

1. **Extract a shared core first:** move business logic, file formats, sync, and storage into a Rust crate (or Go module) with tests, and call it from the existing app (Electron via `napi-rs`, .NET via FFI/P-Invoke, Java via JNI/ Panama, Qt via C ABI).
2. **Electron + `napi-rs` first:** replace hot paths with native modules while the Electron shell stays; measure gains against the Stage 0 baseline.
3. **Swap the shell per window/feature:** run the new Tauri/Wails/native shell for one window or workflow, keep the old app for the rest, and share the core crate and local data format.
4. **Keep data compatibility:** local databases, config, and keychain entries must be readable by both versions during rollout; use expand-contract for local schema changes.
5. **Cut over per OS:** ship the new shell on the OS with the best parity first; keep signed rollback to the previous version.

Every phase ends with verification: desktop baseline re-measured on the OS matrix, UI parity checks, the security gate above, and the Go/No-Go re-challenge before expanding scope.
