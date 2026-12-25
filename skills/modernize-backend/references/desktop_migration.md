# Desktop Application Migration Playbook (Electron / Qt / WPF / WinForms / JavaFX / Swing / Tk -> Tauri v2, Wails, or Native Rust GUI)

Use this guide when evaluating or planning a migration of a **desktop application** to **Tauri v2 (Rust)** ([v2.tauri.app](https://v2.tauri.app/)), **Wails (Go)**, a **single-codebase Rust UI** (**Dioxus** Desktop / Fullstack, with Web, Mobile, and SSR targets), a **GPU-rendered Rust UI** (**GPUI**, [gpui.rs](https://gpui.rs/)), a **native Rust GUI** (`egui`, `iced`, `Slint`, `Dioxus Native`), or a **native Rust GPU UI** such as **Rune** ([anomalyco/rune](https://github.com/anomalyco/rune); standalone MIT framework, pre-release; powers OpenCode Desktop since v2.6.0), or when deciding to keep the current shell and only extract hot paths. Desktop migrations are non-1:1: the UI toolkit, the WebView engine, the IPC bridge, OS integrations, and the update/signing pipeline all change together.

Start with the Step 4 baseline. Before approval, inventory the existing UI and propose any visible changes separately. Plan extraction, prototypes and the rollout below as future waves. Implement only approved work.

## Step 1: Always Evaluate All Paths (Mandatory Counter-Proposal)

Pick the target from [framework_selector.md](framework_selector.md) (desktop rows) and compare at least these paths against the Stage 0 desktop baseline:

### Path A: Keep the current shell, extract hot paths (Default Counter-Proposal for Electron)
- **Electron + Rust `napi-rs` native modules:** move CPU-heavy work (parsing, indexing, crypto, media, compression) into a Rust addon; keep Chromium, DevTools, extensions, and the existing updater.
- **Optimize in place:** upgrade Electron, enable sandbox + context isolation, lazy-load windows, trim bundled Chromium/Node work, audit background timers.
- **Choose Path A if:** the app depends on exact Chromium behavior (WebRTC, codecs, extensions, DevTools), the measured pain is one hot path, or signing/updater migration risk outweighs the RAM/bundle savings.

### Default desktop target (v6)

**Tauri v2 + Vite+ (`vp`) + Bun is the default desktop target** for fast delivery, the full web ecosystem and accessibility semantics, and small-to-medium teams. **GPUI is the advanced native Rust option** (see the GPUI deep-dive), chosen only when the app needs extreme performance and the team accepts its costs. A **native Rust GPU UI** such as **Rune** is the advanced option when the same Rust UI must also ship to the browser (WebAssembly/WebGPU); see the Rune deep-dive and its trade-off table.

### Path B: WebView shell — Tauri v2 (Rust) or Wails (Go)
- **Rust `Tauri v2`** ([v2.tauri.app](https://v2.tauri.app/)): reuses the existing React/Vue/Svelte/vanilla frontend; Rust commands replace the Electron main process; typed IPC, capability-based permissions, measure installer size and RAM against the baseline.
- **Go `Wails`:** same OS-WebView model with a Go backend and generated JS/TS bindings; choose when the team iterates faster in Go.
- **Choose Path B if:** there is an existing web frontend, the team is web-first, and WebView differences across OSes are acceptable (or testable) on the supported OS matrix.
- **Dioxus Desktop / Fullstack**: also a system-WebView shell, but the UI is written in Rust RSX instead of JS/TS. Choose it over Tauri v2 when the UI is being rewritten anyway and the same Rust code should also ship to web and mobile (see the Dioxus deep-dive below).

### Path C: Native Rust GUI (no WebView)
- **Tier 1:** `egui`, `iced`, `Slint` (review license).
- **Tier 2:** `GPUI` ([gpui.rs](https://gpui.rs/); pre-1.0), `Dioxus Native` (Blitz WGPU renderer; experimental).
- **Native Rust GPU UI, pre-release:** `Rune` ([anomalyco/rune](https://github.com/anomalyco/rune); standalone MIT framework pinned by git revision; Metal / DX12 / Vulkan plus CPU fallback, WebAssembly + WebGPU for the web). Reference: OpenCode Desktop v2.6.0.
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

## Step 3: Adoption Signals & Maturity Check

Use the desktop maturity tiers in [framework_selector.md](framework_selector.md) (Tier 1: `egui`/`iced`/`Slint`; Tier 2: `GPUI`/`Dioxus Native`; experimental/avoid for critical prod: `Freya`/`Floem`/`Vizia`/`Zgui`). Do not duplicate that table here.

**Adoption signals:** stable release cadence, maintained platform backends (Windows, macOS, Linux Wayland + X11), accessibility support, text/IME/BiDi quality, packaging examples, and a license compatible with distribution. Always **verify current crate version, MSRV, API stability, feature flags, and licensing** on crates.io before locking a target; tiers shift over time.

## Dioxus Deep-Dive: Single-Codebase Rust (Desktop, Web, Mobile & Fullstack)

Reference: [dioxuslabs.com](https://dioxuslabs.com/) (0.7+ series). **Verify the current crate version and Native/Blitz status on crates.io before locking a target.**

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
- **Maintenance signal:** check active upstream governance, commit cadence, and Native/Blitz roadmap progress before locking a production dependency.

## Tauri v2 Deep-Dive: WebView Shell with Rust Backend (Desktop & Mobile)

Reference: [v2.tauri.app](https://v2.tauri.app/) (`tauri` 2.x). **Verify current crate versions, MSRV, and plugin status on crates.io before locking a target.**

### Architecture
- **System WebView, not a bundled browser:** Tauri renders the frontend (any framework that compiles to HTML/JS/CSS) in the OS WebView through **WRY** (WebView abstraction) and creates windows through **TAO** (a `winit` fork extended with menus and tray). Tauri states apps can be as small as 600 KB because no runtime is shipped.
- **Multi-process model:** a Rust **core process** owns windows, the WebView, and system access; the frontend runs isolated in the WebView process and reaches the core only through message passing.
- **Targets:** Linux, macOS, Windows, **Android**, and **iOS** from a single project. Mobile requires the crate to build a library (`crate-type = ["staticlib", "cdylib", "rlib"]`) with a `#[cfg_attr(mobile, tauri::mobile_entry_point)]` entry point in `lib.rs`. Platform-specific native code is written in **Swift** (iOS) or **Kotlin** (Android) through mobile plugins.

### Typed IPC: commands, channels, events
- **Commands** (`#[tauri::command]`, registered with `tauri::generate_handler![...]`, called with `invoke` from `@tauri-apps/api/core`): request/response calls from frontend to Rust. They can be `async`, accept arguments, and return values or errors; arguments and results must be JSON-serializable. Command names must be unique across modules. Do not mark commands `pub` at crate root (`lib.rs`) because Tauri's generated `__cmd__*` macro collides at crate root; keep `pub` commands in dedicated submodules (e.g., `commands::foo`).
- **Channels** (`tauri::ipc::Channel`): designed for fast, ordered streaming (download progress, child-process output, WebSocket messages). Prefer them for high-throughput data.
- **Events** (`emit`, `emit_to`, `listen`): fire-and-forget messages that either side can send, global or targeted to a webview label. Tauri notes events carry JSON-string payloads, have no strong typing, and are not designed for low latency or high throughput.

### Capability-based ACL / permissions
- **Capabilities** (JSON or TOML files in `src-tauri/capabilities/`) grant or deny **permissions** (for example `core:window:allow-set-title`, `fs:default`) to named windows/webviews, optionally restricted by `platforms` (`linux`, `macOS`, `windows`, `iOS`, `android`).
- A window included in several capabilities **merges** their permissions, so overlapping capabilities widen the boundary.
- By default every command registered with `invoke_handler` is callable from all windows; restrict app commands explicitly with `AppManifest::commands` in `build.rs` when needed.
- Migration rule: map every Electron `preload`/`contextBridge` API to the smallest set of commands and plugin permissions per window; never grant broad `fs`, `shell`, or `process` permissions to a renderer.

### Official plugin ecosystem
Desktop/system plugins include updater, dialog, file system, shell, process, opener, clipboard, notification, global shortcut, single instance, autostart, deep linking, tray/positioner, window state, store, SQL (via `sqlx`), stronghold, HTTP client, logging, and OS info. Mobile-oriented plugins include barcode scanner, biometric, geolocation, haptics, and NFC. Each plugin has its own permissions that must be granted in capabilities. Community plugins are listed on the same page and in Awesome Tauri; audit each one as a supply-chain dependency.

### Frontend toolchain: Vite+ (`vp`) with Bun
- Build the Tauri v2 (or Wails) web frontend with **Vite+ (`vp`) and Bun (>= 1.5)** instead of plain Vite + npm: `bun install`, `vp dev`, `vp check` (format, lint, types) and `vp build`. Existing Vite projects can move with `vp migrate`. Commit `bun.lock`.
- In `src-tauri/tauri.conf.json`, point `build.beforeDevCommand` to `bun run dev` (or `vp dev`), `build.beforeBuildCommand` to `bun run build` (or `vp build`), `build.devUrl` to the Vite+ dev server and `build.frontendDist` to the `dist` output.
- **`beforeBuildCommand` working directory:** the Tauri CLI runs it from the workspace root (where `src-tauri/` lives), so `cd ../ui && bun run build` fails. With the frontend in `ui/`, use `"beforeBuildCommand": "bun run --cwd ui build"` (the `build` script runs `vp build`); apply the same to `beforeDevCommand`.
- **`vp check` hygiene:** keep `node_modules/` and `dist/` in `.gitignore` or add them to `ignorePatterns`; otherwise `vp check` scans `node_modules` and reports thousands of false errors. Add `src/vite-env.d.ts` with `/// <reference types="vite/client" />` (or a `declare module "*.css";`) so `import "./styles.css"` passes `vp check`.
- **Bun on minimal Linux:** the Bun installer needs `unzip` preinstalled (install it first in minimal images/containers).
- **Linux build hosts (RHEL 9 / Rocky 9):** Tauri v2 does not build or run natively there (`webkit2gtk4.1-devel` and `libsoup3-devel` are unavailable; only `webkit2gtk-4.0` ships, and `glib 2.68.4 < 2.70`). For Linux CI/builds of glibc binaries and packages (`.deb`/`.rpm`/AppImage) use a Debian 13+ (trixie) or Ubuntu 26.04+ LTS container (or a Fedora release with `webkit2gtk4.1-devel`). **Alpine 3.25+** also ships `webkit2gtk-4.1-dev` and is supported by Tauri v2, but only for **musl** targets: Alpine binaries do not run on glibc desktops, Alpine containers ship no fonts (install e.g. `font-dejavu`), and Rust on musl defaults to static linking (use `-C target-feature=-crt-static` or `*-static` packages, which not every Tauri dependency provides).
- **Clippy on Rust 1.100+:** a global `expect_used = "deny"` under `[lints.clippy]` in `Cargo.toml` also applies to `#[cfg(test)]` code. Prefer `#![deny(clippy::unwrap_used, clippy::expect_used)]` on the production crate root plus `#[cfg_attr(test, allow(clippy::unwrap_used, clippy::expect_used))]`, and remove unused dependencies (`cargo machete`/`cargo udeps` or manual review).

### Electron -> Tauri v2 migration gotchas
- **No Node.js in the frontend:** renderer code that uses `fs`, `path`, `child_process`, native addons, or other Node APIs must move to Rust commands or official plugins.
- **IPC rewrite:** `ipcMain`/`ipcRenderer`/`contextBridge` become commands, channels, and events with a typed contract; generate TS types from Rust where possible.
- **WebView drift:** WebView2 (Chromium) on Windows vs WKWebView (WebKit) on macOS/iOS vs WebKitGTK on Linux; test CSS, media codecs, WebRTC, storage, and custom protocols per OS (see Step 5).
- **Updater migration:** existing installed Electron users must be moved to the Tauri updater (`tauri-plugin-updater`, signed artifacts); plan the bridge release and rollback.
- **Linux baseline:** WebKitGTK versions differ across distributions; record the minimum supported distro in the OS matrix.
- **Tray, global shortcuts, deep links, file associations:** each is a plugin/capability and can behave differently on Wayland vs X11.
- **Production CSP:** never ship `"app": { "security": { "csp": null } }` in production; define a restrictive Content Security Policy covering scripts, styles, connect-src, and custom protocols.
- **Tauri v2 least privilege:** capabilities default to `core:default` plus only the specific commands each window needs; no wildcard `shell`, `fs` or `http` permissions. CSP requires `script-src 'self'` with no `'unsafe-inline'`.
- **Locks across `.await`:** never hold a `std::sync::Mutex` guard across an `.await` inside an `async fn` command; use `tokio::sync::Mutex` only when a lock must span async work, or drop synchronous guards before awaiting.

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

**Positioning (v6):** GPUI is the *advanced* native Rust desktop option alongside the default Tauri v2 + Vite+ (`vp`) + Bun. Consider it when the app requires extreme performance — GPU rendering targeting 120 FPS, roughly ~290 MB RAM versus multi-GB Electron footprints, sub-second cold start, and no garbage-collection pauses (figures reported for GPUI-based rewrites such as Discord's Project Phoenix desktop client, which replaces Electron; re-measure on your own app and OS matrix) — **and** the team can absorb **pre-1.0 API churn**, the experimental maturity of **AccessKit**-based accessibility, and embedding OS webviews whenever web content must be shown inside the app. Otherwise keep Tauri v2 + Vite+ + Bun.

Reference: [gpui.rs](https://gpui.rs/), [zed-industries/gpui](https://github.com/zed-industries/gpui), and [`gpui` on crates.io](https://crates.io/crates/gpui) (pre-1.0, Apache-2.0). **Verify current crate version, companion crate names (e.g., `gpui-component`), and API stability on crates.io before locking a target.**

### Architecture
- **GPU rendering, no HTML/CSS/DOM/WebView:** GPUI draws directly on each platform's graphics API (Metal, DirectX 11, wgpu) with a stated goal of a new frame every 8 ms (120 fps).
- **Hybrid immediate/retained model:** state lives in retained **entities**; views are `Entity<T>` types implementing `Render`, which build an element tree from the current state (like React, but without a Virtual DOM, diffing, or hooks). GPUI rebuilds and redraws when the view calls `cx.notify()`.
- **Elements vs components:** `Render` for stateful views; `RenderOnce` (often with `#[derive(IntoElement)]`) for stateless components built while constructing the tree.
- **Styling:** flexbox layout with Tailwind-like Rust methods (`.flex()`, `.gap_3()`, `.px_3()`, `.hover(...)`).
- **Actions and key bindings:** define an action once (`actions!(...)`), then bind it to a shortcut (`cx.bind_keys`), a menu item (`cx.set_menus`), or a button. GPUI talks to macOS, Windows, and Linux directly for windows, menus, shortcuts, file dialogs, clipboard, and input methods.
- **Crates:** `gpui` provides the UI types and `gpui_platform` connects them to the OS; upgrade both together. On Linux/FreeBSD enable the `wayland` and/or `x11` features of `gpui_platform` (neither is on by default).
- **Platforms:** macOS, Windows, Linux, FreeBSD, and the web via WebAssembly (WebGPU or WebGL2; multithreaded web builds need nightly Rust). **iOS support is experimental.**

### Production signals
- **Zed** (multiplayer code editor) and **Delta** (code forge on desktop and web) are built on GPUI.
- **Large consumer adoption:** major Electron apps (e.g., Discord Phoenix) are moving desktop clients to GPUI with native mobile UIs over a **shared Rust core**. Treat this as evidence that GPUI can scale to complex desktop apps, while validating pre-1.0 API churn and AccessKit screen-reader coverage directly for your own product.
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
8. **Counter-proposal check:** compare the spike against Tauri v2 (keep web UI), Electron + `napi-rs`, and Tier 1 native GUI after the approved spike and before expanding scope.

### Mandatory counter-proposals
- **Counter-proposal A:** **Tauri v2** when an existing web frontend can be reused.
- **Counter-proposal B:** **Tier 1 native GUI** (`iced` / `Slint`) or **Electron + `napi-rs`** / keep and optimize the current toolkit when pre-1.0 churn or accessibility risk is unacceptable.

## Native Rust GPU UI / Rune Deep-Dive: Custom GPU-Rendered Rust UI for Desktop and Web

**Positioning:** a **native Rust GPU UI** draws the whole UI in Rust on the GPU, with no HTML/CSS/DOM and no WebView or Chromium at startup. It is a third desktop family next to the default **Tauri v2 + Vite+ (`vp`) + Bun** and **Electron**. Two kinds exist:

- **Standalone, adoptable native Rust GUI frameworks:** **GPUI** (pre-1.0), **Slint**, **Iced**, **egui**, and **Dioxus Native** (experimental). These are published for third parties and are the normal choice when a project wants a native Rust UI (see Path C and the GPUI deep-dive).
- **Rune** ([anomalyco/rune](https://github.com/anomalyco/rune)): a **standalone, open-source (MIT)** native GPU-rendered Rust UI framework from Anomaly (the OpenCode team), not only an internal engine inside OpenCode. It is **pre-release**: the supported way to depend on it is pinning a git revision of `dev` (`rune = { git = "https://github.com/anomalyco/rune", rev = "<dev rev>" }`); its README describes `0.0.0-dev.N` development snapshots under the crates.io name `rune-ui`, which was not published on crates.io when checked on Dec 25, 2026. The crates.io crate named `rune` is an unrelated embeddable scripting language. The earlier [anomalyco/opencode-rune](https://github.com/anomalyco/opencode-rune) repo is archived; OpenCode Desktop now lives in `anomalyco/opencode` `packages/desktop`. Treat Rune as an advanced, fast-moving option: pin a revision and re-check status before locking it.

### Verified Rune architecture (repo docs, Dec 2026)
- **Targets:** macOS, Windows, Linux, iOS, Android, and the web, from one Rust codebase.
- **GPU backends:** wgpu with D3D12 on Windows (WARP software fallback), Vulkan on Linux, Vulkan/GLES on Android, Metal on Apple (a native `objc2-metal` backend is the macOS default), and WebGPU on `wasm32`. A software **CPU rasterizer** (`rune-cpu-boot`) covers first-frame startup, GPU-less fallback, and CPU overlays.
- **Web:** the same UI compiles to WebAssembly and draws on a canvas through **WebGPU**, falling back to the CPU renderer when WebGPU is unavailable (the WebGL2 renderer was retired). Rune's web docs call the web target experimental.
- **Layout, text, motion:** its own retained flexbox/grid layout engine, Parley-based text shaping, and **Windfoil** GPU text rendering, which computes glyph coverage directly from vector outlines so text stays sharp while zooming.
- **Tooling:** `rune-cli` (`rune new`, `rune dev`, `rune bundle`), `rune-kit` components, a React migration guide, and headless mode that renders scenes to PNG, dumps the element tree, and replays scripted input.

### Real-world reference: OpenCode Desktop (v2.6.0, Dec 17, 2026)
Evolution: **Tauri 2 + SolidJS** (web UI in the OS WebView) -> **Electron + SolidJS** (announced Apr 19, 2026) -> **native Rust on Rune** (v2.6.0, Dec 17, 2026).
- **Why Tauri 2 -> Electron:** the team cited WebKit on macOS/Linux rendering its app slower than Chromium and with style inconsistencies across platforms, startup cost and occasional failures from launching the bundled CLI, and running the TypeScript server inside Electron's Node process ([Moving OpenCode Desktop to Electron](https://dev.to/brendonovich/moving-opencode-desktop-to-electron-4hip)).
- **Why Electron -> Rune:** v2.6.0 rewrote Desktop from scratch in Rust on Rune. The [v2.6.0 changelog](https://opencode.ai/changelog/v2.6.0) reports "up to 100x faster", UI memory "as low as 40 MB" with CPU rendering and "90 MB" with GPU rendering as reported by Windows Task Manager (excluding the separate `opencode` server process), up to 40% smaller installers, no Chromium spawned at startup, and the same app in the browser through the WebAssembly Rune Web UI embedded in `opencode serve`.
- **Windfoil in the product:** Settings expose Renderer (`Automatic`, `GPU`, `CPU`) and text rendering modes; Windfoil is the default on Windows and Linux, CoreText antialiasing on macOS.
- **Browser pane:** the desktop README says the built-in browser pane fetches an isolated **CEF sidecar** (`apps/browser-engine`) lazily on demand ("If you never open it, you never pay for it"). The release notes add that when `browser` is enabled, Desktop downloads a ~134-186 MB browser engine in the background shortly after launch. Plan the sidecar's download, sandbox, and update path as a separate component.
- **Startup figure, secondary source:** a Hacker News comment comparing two benchmark PRs reports Windows warm startup first paint of **556 ms on Electron** ([opencode#50327](https://github.com/anomalyco/opencode/pull/50327)) vs **38.1 ms first frame on Rune** ([opencode-rune#905](https://github.com/anomalyco/opencode-rune/pull/905)), about 14.6x. This is not an official side-by-side measurement; re-measure on your own app.
- **Lesson:** moving between shells is cheap only if the UI is rewritten anyway. OpenCode changed desktop shells twice in about eight months; each move had a concrete measured or platform reason, not a framework preference.

### Choosing between Tauri 2 + Vite+ / Bun, Electron, and a native Rust GPU UI

| Choose | When | Give up / watch |
| --- | --- | --- |
| **Tauri v2 + Vite+ (`vp`) + Bun** (default) | Existing React/Vue/Svelte/vanilla frontend worth keeping; web-first team; incremental Electron migration; official plugins, updater, and desktop + mobile from one project; small-to-medium teams | Per-OS WebView drift (WebView2 / WKWebView / WebKitGTK); Chromium-only behavior |
| **Electron** (keep, or move to it) | Exact Chromium behavior is required (rendering parity, codecs, WebRTC, extensions, DevTools); WebView drift across OSes is the measured pain; the app needs Node in the main process; signing/updater migration risk outweighs savings | Larger bundle and memory; Chromium update cadence |
| **Standalone native Rust GUI** (GPUI, Slint, Iced, egui, Dioxus Native) | UI is rewritten anyway; no WebView drift wanted; native toolkit source (Qt, WPF, WinForms, JavaFX, Swing, Tk); team is Rust-first | UI rewrite; accessibility must be rebuilt and tested; smaller widget ecosystem |
| **Rune** (custom-engine class, standalone but pre-release) | Same reasons as a native Rust GPU UI, **plus** one Rust UI must ship as native desktop and as a WebAssembly/WebGPU web app; extreme startup/memory targets on a dense, text-heavy workspace | Pre-release API and git-pinned dependency; full UI rewrite in Rust; browser engine only through a separate sidecar; verify accessibility and platform integrations |

**Decision rules:**
1. Keep **Tauri v2 + Vite+ (`vp`) + Bun** as the default whenever a web frontend can be reused and WebView differences are acceptable or testable on the OS matrix.
2. Electron is justified when Chromium parity or Node integration is a requirement, or when WebView drift is the proven problem and the UI must stay web technology (OpenCode's Tauri -> Electron step).
3. A native Rust GPU UI makes sense when the UI is being rewritten anyway and startup, memory, frame pacing, or identical rendering across OSes is the measured goal. Prefer a standalone framework (GPUI, Slint, Iced, egui) unless the product also needs the same UI in the browser through WebAssembly/WebGPU, where Rune is the reference design.
4. Always compare against Path A (keep the shell, extract hot paths) and measure against the Step 4 baseline before recommending a shell change.

### Risks specific to a native Rust GPU UI / Rune migration
- **Full UI rewrite:** JS/TS components, npm libraries, and UI tests do not carry over; inventory every screen and widget.
- **Pre-release dependency (Rune):** pin a `dev` revision, keep every Rune dependency on the same URL and revision, and budget upgrade time.
- **Web content:** embedded web pages need a separate engine (OpenCode uses an on-demand CEF sidecar), with its own download size, sandbox, and updates.
- **Accessibility, IME, and platform integration:** custom-drawn UI must expose roles and labels explicitly; test screen readers, IME/BiDi, Wayland/X11, updater, signing, tray, and deep links per OS.
- **Benchmark claims:** vendor "up to Nx" figures are not a baseline; measure cold/warm start, memory, and frame pacing on your own OS matrix.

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

Use the four buckets from `paradigm-migration-planner` for every desktop capability and the [blueprint checklist](paradigm_gap_planning.md) for the handoff. The common gaps:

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

Before cutover, audit the desktop app with the Layer 04 `security-audit` companions inside `migration-suite` (pair with mandatory `migration-security-review`):

- `references/04-verification-and-security/security-audit/DESKTOP-MOBILE-AND-LOCAL-IPC.md` — IPC commands, deep links / protocol handlers, WebView bridges, updaters, privileged helpers, and local daemons.
- `references/04-verification-and-security/security-audit/CLIENT-SIDE.md` — browser-side behavior inside WebView apps (DOM sinks, `postMessage`, origins, storage).
- `references/04-verification-and-security/security-audit/SUPPLY-CHAIN-AND-RELEASE.md` — update authenticity and release pipeline.

**Electron / IPC and SSH checks** (source audit and migrated target):
- No encryption keys hardcoded in config, main process or renderer bundles.
- No unused ("dead") IPC channels that still allow arbitrary file read/write; remove them or gate them like live channels.
- `shell.openExternal` (and Tauri opener/shell equivalents) only opens an allowlist of schemes and domains.
- Renderer `sandbox` is not `false` (context isolation and `nodeIntegration: false` kept) unless the user accepts a recorded exception.
- CSP is restrictive (no `unsafe-inline`/`unsafe-eval`, no wildcard sources).
- SSH host keys are verified against `known_hosts`/pinned fingerprints; never disable verification or accept unknown keys blindly.
- Legacy encrypted secrets/config formats are migrated safely: unknown or unreadable legacy values fail closed with a clear error instead of crashing the app.

Desktop access checks: a fresh install with an empty local database has a working Day-0 path to create and log in the first administrator; every write command enforces the caller's role (never discard the session/actor); role downgrade or deactivation revokes open sessions; login attempts are rate-limited.

## Step 7: Strangler-Fig / Incremental Desktop Migration

1. **Extract a shared core first:** move business logic, file formats, sync, and storage into a Rust crate (or Go module) with tests, and call it from the existing app (Electron via `napi-rs`, .NET via FFI/P-Invoke, Java via JNI/ Panama, Qt via C ABI). For mobile companions, expose the same core to native Swift/Kotlin UI with **UniFFI** (Mozilla's Rust binding generator) instead of rewriting the UI; this is the shared-core pattern Discord Phoenix uses on iOS/Android.
2. **Electron + `napi-rs` first:** replace hot paths with native modules while the Electron shell stays; measure gains against the Stage 0 baseline.
3. **Swap the shell per window/feature:** run the new Tauri/Wails/native shell for one window or workflow, keep the old app for the rest, and share the core crate and local data format.
4. **Keep data compatibility:** local databases, config, and keychain entries must be readable by both versions during rollout; use expand-contract for local schema changes.
5. **Cut over per OS:** ship the new shell on the OS with the best parity first; keep signed rollback to the previous version.

Every phase ends with verification: desktop baseline re-measured on the OS matrix, UI parity checks, the security gate above, and the Go/No-Go re-challenge before expanding scope.
