# Desktop Application Migration Playbook (Electron / Qt / WPF / WinForms / JavaFX / Swing / Tk -> Tauri v2, Wails, or Native Rust GUI)

Use this guide when evaluating or planning a migration of a **desktop application** to **Tauri v2 (Rust)** ([v2.tauri.app](https://v2.tauri.app/)), **Wails (Go)**, a **single-codebase Rust UI** (**Dioxus** Desktop / Fullstack, with Web, Mobile, and SSR targets), a **GPU-rendered Rust UI** (**GPUI**, [gpui.rs](https://gpui.rs/)), or a **native Rust GUI** (`egui`, `iced`, `Slint`, `Dioxus Native`), or when deciding to keep the current shell and only extract hot paths. Desktop migrations are non-1:1: the UI toolkit, the WebView engine, the IPC bridge, OS integrations, and the update/signing pipeline all change together.

## Step 1: Always Evaluate All Paths (Mandatory Counter-Proposal)

Pick the target from [framework_selector.md](framework_selector.md) (desktop rows) and compare at least these paths against the Stage 0 desktop baseline:

### Path A: Keep the current shell, extract hot paths (Default Counter-Proposal for Electron)
- **Electron + Rust `napi-rs` native modules:** move CPU-heavy work (parsing, indexing, crypto, media, compression) into a Rust addon; keep Chromium, DevTools, extensions, and the existing updater.
- **Optimize in place:** upgrade Electron, enable sandbox + context isolation, lazy-load windows, trim bundled Chromium/Node work, audit background timers.
- **Choose Path A if:** the app depends on exact Chromium behavior (WebRTC, codecs, extensions, DevTools), the measured pain is one hot path, or signing/updater migration risk outweighs the RAM/bundle savings.

### Path B: WebView shell — Tauri v2 (Rust) or Wails (Go)
- **Rust `Tauri v2`** ([v2.tauri.app](https://v2.tauri.app/)): reuses the existing React/Vue/Svelte/vanilla frontend; Rust commands replace the Electron main process; typed IPC, capability-based permissions, small installer, low RAM.
- **Go `Wails`:** same OS-WebView model with a Go backend and generated JS/TS bindings; choose when the team iterates faster in Go.
- **Choose Path B if:** there is an existing web frontend, the team is web-first, and WebView differences across OSes are acceptable (or testable) on the supported OS matrix.
- **Dioxus Desktop / Fullstack** (stable 0.7.0): also a system-WebView shell, but the UI is written in Rust RSX instead of JS/TS. Choose it over Tauri v2 when the UI is being rewritten anyway and the same Rust code should also ship to web and mobile (see the Dioxus deep-dive below).

### Path C: Native Rust GUI (no WebView)
- **Tier 1:** `egui` (tools, debuggers, dashboards, 3D tooling), `iced` (general-purpose apps), `Slint` (declarative, polished desktop/embedded; review license).
- **Tier 2:** `GPUI` ([gpui.rs](https://gpui.rs/); GPU-accelerated editors, chat clients, and complex workspaces; production use in Zed, Delta, and Discord Phoenix early access; still pre-1.0), `Dioxus Native` (React-like RSX).
- **Choose Path C if:** WebView cross-OS drift is unacceptable, the app needs tight GPU/frame control, or the source is a native toolkit (Qt, WPF, WinForms, JavaFX, Swing, Tk) with no web frontend to reuse. Budget for rewriting the UI and re-validating accessibility.

## Step 2: Source-to-Target Decision Paths

| Source | Primary target | Counter-proposal | Notes |
| --- | --- | --- | --- |
| **Electron** | **Tauri v2** ([v2.tauri.app](https://v2.tauri.app/); frontend reused, Rust backend) | **Electron + `napi-rs`** hot paths; **Wails** if Go team; **`GPUI`** if the UI is redesigned and low frame latency / no WebView drift matter; **`iced`/`Slint`** if WebView drift is unacceptable | Inventory every `ipcMain`/`preload`/`contextBridge` API, Node-only APIs in the renderer, native modules, and Electron-specific APIs (protocol handlers, `BrowserWindow` options, session/partition). |
| **Electron (Go team)** | **Wails** | **Tauri v2**; Electron + `napi-rs` | Same WebView drift analysis as Tauri. |
| **Qt (Widgets/QML)** | **`Slint`** (declarative, closest to QML) or **`iced`** | **`GPUI`** for dense, GPU-heavy workspaces; **Tauri v2 / Wails** if a web UI is acceptable; keep Qt and optimize | Widgets and QML bindings have no 1:1 equivalent; map signals/slots to explicit state/messages. |
| **WPF / WinForms (.NET)** | **`iced`** or **Slint** | **`GPUI`** if GPU rendering and custom-drawn UI matter; **Tauri v2** (web UI) if cross-platform look is fine; keep .NET and modernize (e.g. upgrade runtime) | Data binding, XAML styles, and COM/Win32 interop are gaps; Windows-only apps may not need cross-platform toolkits. |
| **JavaFX / Swing** | **`iced`** or **`egui`** (internal tools) | **Tauri v2 / Wails** | JVM desktop distribution (bundled JRE) vs single native binary is a key baseline metric. |
| **Tk / other scripting GUIs** | **`egui`** (tools) or **`iced`** | **Tauri v2** | Often small apps; compare rewrite cost vs keeping the script runtime. |

## Step 3: Rust Native GUI Maturity Tiers & Adoption Signals

| Tier | Toolkit | Best fit | Caveats |
| --- | --- | --- | --- |
| **Tier 1** | **`egui`** | Tools, debuggers, telemetry dashboards, 3D/game tooling (immediate-mode) | Accessibility and OS-native look/feel are weaker; less ideal for consumer apps with complex accessibility needs. |
| **Tier 1** | **`iced`** | General-purpose cross-platform desktop apps (Elm-inspired retained-mode; proven in COSMIC) | Widget set and platform integrations may need custom work. |
| **Tier 1** | **`Slint`** | Declarative `.slint` UI; polished desktop & embedded | **License review required:** GPLv3 vs commercial/royalty-free options. |
| **Tier 2** | **`GPUI`** ([gpui.rs](https://gpui.rs/)) | Ultra-low-latency editors, chat clients, and complex workspaces (Zed's GPU-accelerated UI) | Production use in Zed, Delta, and Discord Phoenix (early access, Dec 2026). Still pre-1.0 with breaking API changes; younger third-party widget ecosystem; accessibility via AccessKit needs real screen-reader testing. See the GPUI deep-dive below. |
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

## Tauri v2 Deep-Dive: WebView Shell with Rust Backend (Desktop & Mobile)

Facts below were checked against [v2.tauri.app](https://v2.tauri.app/) and its IPC, capabilities, plugin, architecture, and "Upgrade from Tauri 1.0" pages on Dec 20, 2026 (`tauri` **2.13.1** on crates.io). Re-check versions and plugin status before locking a target.

### Architecture
- **System WebView, not a bundled browser:** Tauri renders the frontend (any framework that compiles to HTML/JS/CSS) in the OS WebView through **WRY** (WebView abstraction) and creates windows through **TAO** (a `winit` fork extended with menus and tray). Tauri states apps can be as small as 600 KB because no runtime is shipped.
- **Multi-process model:** a Rust **core process** owns windows, the WebView, and system access; the frontend runs isolated in the WebView process and reaches the core only through message passing.
- **Targets:** Linux, macOS, Windows, **Android**, and **iOS** from a single project. Mobile requires the crate to build a library (`crate-type = ["staticlib", "cdylib", "rlib"]`) with a `#[cfg_attr(mobile, tauri::mobile_entry_point)]` entry point in `lib.rs`. Platform-specific native code is written in **Swift** (iOS) or **Kotlin** (Android) through mobile plugins.

### Typed IPC: commands, channels, events
- **Commands** (`#[tauri::command]`, registered with `tauri::generate_handler![...]`, called with `invoke` from `@tauri-apps/api/core`): request/response calls from frontend to Rust. They can be `async`, accept arguments, and return values or errors; arguments and results must be JSON-serializable. Command names must be unique across modules, and commands defined in `lib.rs` cannot be `pub`.
- **Channels** (`tauri::ipc::Channel`): designed for fast, ordered streaming (download progress, child-process output, WebSocket messages). Prefer them for high-throughput data.
- **Events** (`emit`, `emit_to`, `listen`): fire-and-forget messages that either side can send, global or targeted to a webview label. Tauri notes events carry JSON-string payloads, have no strong typing, and are not designed for low latency or high throughput.

### Capability-based ACL / permissions
- **Capabilities** (JSON or TOML files in `src-tauri/capabilities/`) grant or deny **permissions** (for example `core:window:allow-set-title`, `fs:default`) to named windows/webviews, optionally restricted by `platforms` (`linux`, `macOS`, `windows`, `iOS`, `android`).
- A window included in several capabilities **merges** their permissions, so overlapping capabilities widen the boundary.
- By default every command registered with `invoke_handler` is callable from all windows; restrict app commands explicitly with `AppManifest::commands` in `build.rs` when needed.
- Migration rule: map every Electron `preload`/`contextBridge` API to the smallest set of commands and plugin permissions per window; never grant broad `fs`, `shell`, or `process` permissions to a renderer.

### Official plugin ecosystem
Desktop/system plugins include updater, dialog, file system, shell, process, opener, clipboard, notification, global shortcut, single instance, autostart, deep linking, tray/positioner, window state, store, SQL (via `sqlx`), stronghold, HTTP client, logging, and OS info. Mobile-oriented plugins include barcode scanner, biometric, geolocation, haptics, and NFC. Each plugin has its own permissions that must be granted in capabilities. Community plugins are listed on the same page and in Awesome Tauri; audit each one as a supply-chain dependency.

### Electron -> Tauri v2 migration gotchas
- **No Node.js in the frontend:** renderer code that uses `fs`, `path`, `child_process`, native addons, or other Node APIs must move to Rust commands or official plugins.
- **IPC rewrite:** `ipcMain`/`ipcRenderer`/`contextBridge` become commands, channels, and events with a typed contract; generate TS types from Rust where possible.
- **WebView drift:** WebView2 (Chromium) on Windows vs WKWebView (WebKit) on macOS/iOS vs WebKitGTK on Linux; test CSS, media codecs, WebRTC, storage, and custom protocols per OS (see Step 5).
- **Updater migration:** existing installed Electron users must be moved to the Tauri updater (`tauri-plugin-updater`, signed artifacts); plan the bridge release and rollback.
- **Linux baseline:** WebKitGTK versions differ across distributions; record the minimum supported distro in the OS matrix.
- **Tray, global shortcuts, deep links, file associations:** each is a plugin/capability and can behave differently on Wayland vs X11.

### Tauri v1 -> v2 upgrade notes
- The v2 CLI ships `cargo tauri migrate` (or `npm run tauri migrate`), which automates most changes; the guide says it is not a substitute for reading the full upgrade page.
- **Config:** `tauri` key renamed to `app`; `package` removed (`productName`/`version` move to top level); `build.distDir` -> `frontendDist`, `build.devPath` -> `devUrl`; `systemTray` -> `trayIcon`; `allowlist` removed and replaced by permissions/capabilities; `bundle.identifier` moves to top level.
- **APIs moved to plugins:** dialog, fs (frontend), http, shell, clipboard, global shortcut, notification, process, updater, and CLI are now `tauri-plugin-*` / `@tauri-apps/plugin-*`; `@tauri-apps/api/tauri` became `@tauri-apps/api/core`.
- **Updater:** set `bundle > createUpdaterArtifacts`; use `v1Compatible` when upgrading v1 apps that were already distributed.
- **Events:** redesigned around event targets (`emit` to all listeners, `emit_to` for a specific target).
- **Mobile:** convert the crate to a library with `lib.rs` as described above.

### Mandatory counter-proposals & risks
- **Counter-proposal:** keep Electron and extract hot paths with `napi-rs`; **Wails** for a Go team; **Dioxus** when the UI is rewritten in Rust anyway; **GPUI** when WebView drift or frame latency is the core problem and the team accepts rewriting the UI in Rust.
- **Risks:** per-OS WebView differences, Linux WebKitGTK baseline, plugin permission sprawl, and updater migration for installed users.

## GPUI Deep-Dive: GPU-Rendered Rust UI without HTML or WebView

Facts below were checked against [gpui.rs](https://gpui.rs/), its docs (views and elements, accessibility, Linux, web), the [GPUI repository README](https://github.com/zed-industries/gpui) and [`gpui` on crates.io](https://crates.io/crates/gpui) on Dec 20, 2026 (`gpui` **0.3.0**, Apache-2.0, now in its own repository separate from Zed). Discord Phoenix status comes from [Ars Technica, Dec 11, 2026](https://arstechnica.com/gadgets/2026/12/discord-is-ditching-electron-for-a-new-rust-based-client/). Re-check version and API stability before locking a target.

### Architecture
- **GPU rendering, no HTML/CSS/DOM/WebView:** GPUI draws directly on each platform's graphics API (Metal, DirectX 11, wgpu) with a stated goal of a new frame every 8 ms (120 fps).
- **Hybrid immediate/retained model:** state lives in retained **entities**; views are `Entity<T>` types implementing `Render`, which build an element tree from the current state (like React, but without a Virtual DOM, diffing, or hooks). GPUI rebuilds and redraws when the view calls `cx.notify()`.
- **Elements vs components:** `Render` for stateful views; `RenderOnce` (often with `#[derive(IntoElement)]`) for stateless components built while constructing the tree.
- **Styling:** flexbox layout with Tailwind-like Rust methods (`.flex()`, `.gap_3()`, `.px_3()`, `.hover(...)`).
- **Actions and key bindings:** define an action once (`actions!(...)`), then bind it to a shortcut (`cx.bind_keys`), a menu item (`cx.set_menus`), or a button. GPUI talks to macOS, Windows, and Linux directly for windows, menus, shortcuts, file dialogs, clipboard, and input methods.
- **Crates:** `gpui` provides the UI types and `gpui_platform` connects them to the OS; upgrade both together. On Linux/FreeBSD enable the `wayland` and/or `x11` features of `gpui_platform` (neither is on by default).
- **Platforms:** macOS, Windows, Linux, FreeBSD, and the web via WebAssembly (WebGPU or WebGL2; multithreaded web builds need nightly Rust). **iOS support is experimental.**

### Production signals (Dec 2026)
- **Zed** (multiplayer code editor) and **Delta** (code forge on desktop and web) are built by the GPUI creators.
- **Discord Phoenix:** Discord began a gradual early-access rollout to Nitro subscribers on Windows, macOS, Linux, iOS, and Android. On desktop, Phoenix replaces Electron with GPUI; on mobile it replaces React Native with native UI over a **shared Rust core**. Discord says it will eventually replace the current app, with no general-availability date announced. Treat this as strong evidence that GPUI can carry a very large consumer app, not as proof that every accessibility or platform gap is closed: Ars Technica notes GPUI is pre-1.0 and that leaving Chromium gives up its mature accessibility stack.
- Other apps listed on gpui.rs include Cap, OpenLogi, Quiet.md, Sonora, DBDelve, and GitComet.

### Choosing GPUI vs the alternatives

| Choose | When | Give up |
| --- | --- | --- |
| **GPUI** | UI is rewritten anyway; dense, latency-sensitive desktop workspace; identical GPU rendering on every OS without WebView drift; Rust-first team | Existing JS/TS UI and npm libraries; browser semantics; stable 1.0 API |
| **Tauri v2** ([v2.tauri.app](https://v2.tauri.app/)) | Large existing web frontend to keep; incremental Electron migration; need official plugins and iOS/Android from the same project | One rendering engine per OS (WebView drift); Chromium-only APIs |
| **`iced` / `Slint`** | General-purpose native apps with a more stable Tier 1 toolkit (Slint: license review) | GPUI's editor-grade virtualization/text performance focus |
| **`egui`** | Internal tools, debuggers, dashboards, 3D tooling | Polished consumer look; stronger accessibility |
| **Dioxus Desktop** | One Rust codebase for web, desktop, and mobile with HTML/CSS in a WebView | Native GPU rendering; npm ecosystem |

### Trade-offs and risks
- **Pre-1.0 API:** the repository states GPUI "is pre-1.0 and evolves actively alongside Zed and Delta, so releases can include breaking API changes." Pin versions and budget upgrade time.
- **No MSRV guarantee:** GPUI tracks the latest stable Rust.
- **Ecosystem maturity:** the third-party widget/component ecosystem is younger than web or Qt; expect to build or adapt components (for example virtualized lists, rich text, editors). Evaluate community kits on their own maintenance record.
- **Accessibility:** GPUI exposes roles, labels, and state to the OS through **AccessKit** (VoiceOver, Narrator, Orca). Because custom-drawn UI has no browser accessibility tree, every control needs explicit roles/labels, stable IDs, and keyboard navigation, and must be tested with real screen readers.
- **Platform APIs:** updater, code signing, crash reporting, tray, deep links, and auto-launch are not a plugin ecosystem like Tauri's; inventory each OS integration and classify it as a gap.
- **Linux:** Wayland vs X11 backends are feature flags; native file dialogs need `xdg-desktop-portal` plus a portal backend; some compositors lack fractional-scaling protocols.
- **Mobile:** iOS is experimental and there is no first-class Android target; for mobile, follow the shared-core pattern (Rust core + native UI, e.g. via **UniFFI**) as Discord did.

### Migration checklist (Electron / Qt / WPF -> GPUI)
1. **Baseline:** measure cold start, idle/peak RSS, bundle size, frame pacing, and idle wakeups on the OS matrix (Step 4).
2. **Extract the core:** move business logic, storage, sync, and file formats into a plain Rust crate with tests; call it from the old app first (Step 7).
3. **Inventory UI:** list every screen, component, shortcut, menu, tray item, and OS integration; mark which widgets exist in GPUI examples and which must be built.
4. **Spike:** build the most demanding screen (largest list/virtualization, text input with IME, video/media if any) and measure frame pacing and input latency against the baseline.
5. **Accessibility pass:** assign roles, labels, state, and stable IDs; test with VoiceOver, Narrator, and Orca plus keyboard-only navigation.
6. **Platform pass:** Linux Wayland + X11, HiDPI/fractional scaling, file dialogs via portals, clipboard, notifications, deep links.
7. **Distribution:** signing/notarization, updater, and migration of installed users; keep signed rollback.
8. **Counter-proposal check:** compare the spike against Tauri v2 (keep web UI), Electron + `napi-rs`, and Tier 1 native GUI before the plan-validation gate.

### Mandatory counter-proposals
- **Counter-proposal A:** **Tauri v2** when an existing web frontend can be reused.
- **Counter-proposal B:** **Tier 1 native GUI** (`iced` / `Slint`) or **Electron + `napi-rs`** / keep and optimize the current toolkit when pre-1.0 churn or accessibility risk is unacceptable.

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

1. **Extract a shared core first:** move business logic, file formats, sync, and storage into a Rust crate (or Go module) with tests, and call it from the existing app (Electron via `napi-rs`, .NET via FFI/P-Invoke, Java via JNI/ Panama, Qt via C ABI). For mobile companions, expose the same core to native Swift/Kotlin UI with **UniFFI** (Mozilla's Rust binding generator) instead of rewriting the UI; this is the shared-core pattern Discord Phoenix uses on iOS/Android.
2. **Electron + `napi-rs` first:** replace hot paths with native modules while the Electron shell stays; measure gains against the Stage 0 baseline.
3. **Swap the shell per window/feature:** run the new Tauri/Wails/native shell for one window or workflow, keep the old app for the rest, and share the core crate and local data format.
4. **Keep data compatibility:** local databases, config, and keychain entries must be readable by both versions during rollout; use expand-contract for local schema changes.
5. **Cut over per OS:** ship the new shell on the OS with the best parity first; keep signed rollback to the previous version.

Every phase ends with verification: desktop baseline re-measured on the OS matrix, UI parity checks, the security gate above, and the Go/No-Go re-challenge before expanding scope.
