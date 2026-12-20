# Desktop Application Migration Playbook (Electron / Qt / WPF / WinForms / JavaFX / Swing / Tk -> Tauri v2, Wails, or Native Rust GUI)

Use this guide when evaluating or planning a migration of a **desktop application** to **Tauri v2 (Rust)**, **Wails (Go)**, or a **native Rust GUI** (`egui`, `iced`, `Slint`, `GPUI`, `Dioxus Native`), or when deciding to keep the current shell and only extract hot paths. Desktop migrations are non-1:1: the UI toolkit, the WebView engine, the IPC bridge, OS integrations, and the update/signing pipeline all change together.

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
| **Tier 2** | **`Dioxus Native`** | React-like RSX with a native renderer | Still maturing vs Dioxus Desktop (WebView). |
| **Experimental** | **`Freya`, `Floem`, `Vizia`, `Zgui`** | Prototypes only | Avoid for critical production migrations (high ecosystem/maintenance risk). |

**Adoption signals:** stable release cadence, maintained platform backends (Windows, macOS, Linux Wayland + X11), accessibility support, text/IME/BiDi quality, packaging examples, and a license compatible with distribution. Always **verify current crate maturity, API stability, and licensing** (crates.io downloads, changelog, license file) before locking a target; tiers shift over time.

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
