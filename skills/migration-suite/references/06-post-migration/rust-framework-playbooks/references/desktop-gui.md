# Desktop & Native GUI Playbooks (Rust)

Keep existing UI behavior unless the change is explicitly approved. Verify the same user interaction on each supported OS. For IPC changes, test an authorized call and rejection from an unauthorized window.

---

**Default vs advanced (v6):** **Tauri v2 + Vite+ (`vp`) + Bun** is the default desktop target (fast delivery, web ecosystem and accessibility, small-to-medium teams). **GPUI** is the advanced native option for extreme performance (120 FPS GPU rendering, ~290 MB RAM vs multi-GB Electron, sub-second cold start, no GC pauses) when the team accepts pre-1.0 API churn, experimental AccessKit accessibility maturity, and OS webviews for embedded web content. **Rune** ([anomalyco/rune](https://github.com/anomalyco/rune); MIT, pre-release, pinned by `dev` git revision) is the native Rust GPU UI option when one Rust UI must also ship to the browser through WebAssembly/WebGPU (see section 7). Linux builds follow the three-container matrix in Layer 03 `ci-cd-and-automation` → `references/rust-go-container-ci-and-deploy.md`.

## 1. Tauri v2 (Web UI + Rust Core, Desktop & Mobile)

*Target fit:* Electron migrations or desktop (+ mobile) apps reusing an existing React/Vue/Svelte/Solid frontend. *(Framework selection lives in Layer 01 `framework_selector.md`.)*

### Day-2 maintenance & adding a new feature
- **Layout:** Keep Rust domain logic in pure modules under `src-tauri/src/` (e.g. `commands/`, `domain/`, `state.rs`), separate from thin `#[tauri::command]` wrappers.
- **Adding a feature (3-step contract):**
  1. Write a pure Rust function + unit test, then expose a thin `#[tauri::command]` returning `Result<T, AppError>` (where `AppError` implements `serde::Serialize`).
  2. Register it in `tauri::generate_handler![...]` inside `src-tauri/src/lib.rs` (using `lib.rs` keeps desktop + mobile entrypoints unified).
  3. Grant the minimum required permissions in `src-tauri/capabilities/*.json` and call it from the frontend via `invoke("cmd_name", { ... })` (or typed bindings via `tauri-specta`).
- **State & async:** Manage shared state with `app.manage(AppState::new())` and `State<'_, AppState>`. Use `async fn` commands for I/O so the main UI thread never freezes.
- **Frontend toolchain:** build the web UI with **Vite+ (`vp`) and Bun (>= 1.5)**: `bun install`, `vp dev`, `vp check`, `vp build`; set `beforeDevCommand`/`beforeBuildCommand` in `tauri.conf.json` accordingly. Capabilities stay least-privilege (`core:default` plus needed commands, no wildcard `shell`/`fs`/`http`), and CSP uses `script-src 'self'` without `'unsafe-inline'`.
- **Frontend build gotchas (verified):** the Tauri CLI runs `beforeBuildCommand` from the workspace root, so use `bun run --cwd ui build` instead of `cd ../ui`; keep `node_modules`/`dist` in `.gitignore` or `ignorePatterns` and add `src/vite-env.d.ts` (`/// <reference types="vite/client" />`) so `vp check` passes cleanly; the Bun installer needs `unzip` on minimal Linux; RHEL 9 / Rocky 9 cannot build or run Tauri v2 natively (no `webkit2gtk4.1-devel`/`libsoup3-devel`, `glib 2.68.4 < 2.70`), so build glibc Linux binaries/packages (`.deb`/`.rpm`) in a Debian 13+ (trixie) / Ubuntu 26.04+ LTS container; Alpine 3.25+ (`webkit2gtk-4.1-dev`) works only for musl targets (install `font-dejavu`; mind musl static linking: `-C target-feature=-crt-static` or `*-static` packages).
- **Testing:** Test domain modules with standard `cargo test`; test IPC/window integration with `tauri::test::mock_builder()` (requires `tauri = { version = "2", features = ["test"] }` in `[dev-dependencies]`).

### Real pitfalls & anti-patterns
- **Tauri v1 patterns in v2:** `tauri.conf.json` `allowlist` is gone in v2 — capabilities under `src-tauri/capabilities/` are mandatory, or plugin calls fail with permission denied.
- **Production CSP & async locks:** Never ship `"app": { "security": { "csp": null } }` in production; never hold a `std::sync::Mutex` guard across an `.await` inside an `async fn` command.
- **Returning non-serializable errors:** `anyhow::Error` does not implement `Serialize`; define a compact `AppError` enum with `thiserror` + `Serialize`.
- **Serde camelCase mismatch:** Tauri automatically converts Rust `snake_case` parameter names to JS `camelCase` in `invoke()` unless `#[tauri::command(rename_all = "snake_case")]` is set.
- **Clippy `expect_used` in tests (Rust 1.100+):** a global `expect_used = "deny"` in `Cargo.toml` `[lints.clippy]` also fails `#[cfg(test)]`; use `#![deny(clippy::unwrap_used, clippy::expect_used)]` in production code with `#[cfg_attr(test, allow(...))]`, and check for unused dependencies.
- **Command visibility in `lib.rs`:** Do not mark `#[tauri::command]` functions `pub` at crate root (`lib.rs`) due to `__cmd__*` macro collisions; keep `pub` commands in submodules (e.g. `commands::foo`).
- **Over-broad filesystem/shell capabilities:** Never grant `fs:allow-read-text-file` on `**` or unconstrained shell execution; scope every capability to exact paths/commands.

### Clean code & minimal-surface discipline
- Keep IPC payloads coarse-grained and typed; avoid chatty per-keystroke `invoke` loops when local frontend state suffices.
- Never duplicate business rules in both TypeScript and Rust — Rust owns domain invariants; frontend owns view state.

---

## 2. GPUI (GPU-Accelerated Native Desktop — Zed / Discord Phoenix Class)

*Target fit:* Dense, latency-sensitive native GPU desktop workspaces without WebView/HTML overhead. *(Framework selection lives in Layer 01 `framework_selector.md`.)*

### Day-2 maintenance & adding a new feature
- **Core model:** State lives in `Entity<T>` handles managed by GPUI's `App` / `Context<T>`. Views implement `Render` (`fn render(&mut self, window: &mut Window, cx: &mut Context<Self>) -> impl IntoElement`) using Tailwind-like flex/grid builders (`div().flex().gap_2()...`).
- **Adding a view/feature:**
  1. Define a focused state struct + `Render` impl in its own module.
  2. Wire keyboard actions with `actions!(namespace, [DoThing])` and `.on_action(cx.listener(...))`.
  3. Trigger re-renders explicitly with `cx.notify()` after state mutations; emit cross-view events with `EventEmitter` + `cx.subscribe`.
  4. Run blocking/network work on `cx.background_executor().spawn(...)` and hop back to UI via `cx.spawn(async move |this, cx| ...)` *(async closure syntax requires Rust 2024 edition)*.
- **Testing:** Write deterministic UI and state tests with `#[gpui::test]` and `TestAppContext` (requires `features = ["test-support"]` on `gpui` in `[dev-dependencies]`) — simulate clicks, keystrokes, and async tasks without launching a real OS window.

### Real pitfalls & anti-patterns
- **Outdated blog snippets (`Model<T>` / `View<T>` / `ViewContext`):** Older GPUI articles predate unification into `Entity<T>` and `(window, cx: &mut Context<Self>)`. Verify against your pinned `gpui` crate docs.
- **Re-entrant entity borrows:** Updating an `Entity<T>` while another borrow of the same entity is active panics at runtime; keep `entity.update(cx, |state, cx| ...)` closures short and never nest updates on the same entity.
- **Blocking the foreground executor:** Heavy parsing, disk I/O, or HTTP calls on the foreground executor drop frames immediately; move them to `background_executor()`.
- **Fast-moving upstream API & companion crates:** Verify exact companion crate names (e.g., `gpui-component` — not `gpui-kit`) and pin `gpui` / `gpui_platform` versions together in `Cargo.toml`.

### Clean code & minimal-surface discipline
- Decompose UI into small `RenderOnce` stateless components for pure display and reserve `Entity<T>` for components that truly own mutable state or subscriptions.

---

## 3. Dioxus (Single-Codebase Rust UI: Desktop, Web, Mobile & Fullstack)

*Target fit:* 100% Rust React-like RSX apps spanning Desktop, Web, and Mobile with optional `#[server]` functions. *(Framework selection lives in Layer 01 `framework_selector.md`.)*

### Day-2 maintenance & adding a new feature
- **Adding a feature:** Create a `#[component]` function taking `ReadSignal`/props, manage local state with `use_signal`, derive state with `use_memo`, and run async calls via `use_resource` or `#[server]` functions.
- **Testing:** Keep business logic outside RSX components so it runs under plain `cargo test`; test component rendering against `VirtualDom`.

### Real pitfalls & anti-patterns
- **Version drift (0.5 -> 0.6 -> 0.7+):** Crate names, asset macros (`asset!()`), router features, and base types changed across minors (e.g., `ReadOnlySignal` in 0.6 -> `ReadSignal` in 0.7); always check `Cargo.toml` before writing RSX/router imports.
- **`BorrowMutError` across `.await` or nested scopes:** Never hold `signal.read()` or `signal.write()` borrow guards across `.await` points or nested calls that touch the same signal — copy/extract the value and drop the guard first.
- **Calling hooks conditionally:** Just like React, `use_signal` / `use_effect` must run in identical order on every render — never inside `if` or loops.
- **Mutating signals inside render:** Writing to a signal synchronously during component body evaluation causes infinite re-render loops; mutate inside event handlers or `use_effect`.

### Clean code & minimal-surface discipline
- Pass narrow values or `ReadSignal<T>` into child components instead of passing a giant global app state struct everywhere.

---

## 4. Slint (Declarative Native Desktop & Embedded UI)

*Target fit:* Declarative `.slint` UI separated from Rust logic for desktop or embedded targets *(mandatory license review: GPLv3 / Royalty-Free / Commercial)*. *(Framework selection lives in Layer 01 `framework_selector.md`.)*

### Day-2 maintenance & adding a new feature
- **Adding a feature:** Declare properties, callbacks, and layout in `ui/<view>.slint` -> compile via `slint-build` in `build.rs` -> bind callbacks in Rust with `ui.on_<callback>(...)` and push collections via `ModelRc<T>` / `VecModel<T>`.
- **Thread safety & testing:** `VecModel` / Slint UI handles are `!Send` — never mutate them directly from background threads. Update UI exclusively via `slint::invoke_from_event_loop` holding only a `Weak<MainWindow>`, and use `i_slint_backend_testing` for headless UI tests.

### Real pitfalls & anti-patterns
- **Strong reference cycles:** Capturing a strong `MainWindow` handle inside `on_<callback>` leaks memory; always downgrade with `ui.as_weak()` before moving into closures.
- **Business logic inside `.slint`:** Keep `.slint` strictly declarative (layout, styling, bindings); keep validation, I/O, and domain state in Rust.

### Clean code & minimal-surface discipline
- Keep callback payloads flat structs declared in `.slint` so the UI/Rust boundary stays obvious and small.

---

## 5. Iced (Pure-Rust Elm-Architecture Native Desktop)

*Target fit:* MIT-licensed, pure-Rust Elm-architecture native desktop apps (`State -> Message -> update -> view`). *(Framework selection lives in Layer 01 `framework_selector.md`.)*

### Day-2 maintenance & adding a new feature
- **Check version (0.12 vs 0.13 vs 0.14+):** Iced replaced the `Application` trait (0.12) with the `iced::application(...)` builder (0.13/0.14) and changed `Task` APIs and styling; verify `Cargo.toml` first.
- **Adding a feature:** Add fields to state -> add variants to `enum Message` -> handle transitions + async `Task::perform` in `update` -> wire ongoing streams/timers/hotkeys via `Subscription` -> render pure widgets in `view(&self)`.
- **Testing:** Because `update(&mut self, msg: Message)` is plain Rust, unit-test state transitions directly without a GPU or display server.

### Real pitfalls & anti-patterns
- **Side effects in `view()`:** `view()` must be pure and cheap; never perform I/O, spawn threads, or mutate state inside `view()`.
- **Unstable widget trees / scroll state:** Changing widget hierarchy conditionally without stable IDs resets focus and scroll positions.
- **Giant monolithic `Message` enum:** Split sub-screens into child `State`/`Message` modules mapped via `.map(Message::SubScreen)` once a screen grows past ~15 messages.

### Clean code & minimal-surface discipline
- Emit one semantic `Message` per user intent rather than low-level plumbing messages for every field mutation.

---

## 6. egui (Immediate-Mode Internal Tools & Dashboards)

*Target fit:* Immediate-mode internal tools, debuggers, telemetry visualizers, and quick cross-platform utilities. *(Framework selection lives in Layer 01 `framework_selector.md`.)*

### Day-2 maintenance & adding a new feature
- **Core model:** Implement `eframe::App::update(&mut self, ctx, frame)`. UI is rebuilt each frame from current state; no manual observer wiring.
- **Background work & testing:** Run network/disk work on worker threads communicating via `std::sync::mpsc` / `crossbeam` channels, and call `ctx.request_repaint()` when new data arrives so the UI sleeps at 0% CPU when idle. Use `egui_kittest` for headless widget/snapshot testing.

### Real pitfalls & anti-patterns
- **ID collisions:** Duplicate labels in the same scope (e.g. multiple "Delete" buttons in a loop) share widget state; wrap dynamic rows in `ui.push_id(item.id, |ui| ...)`.
- **Continuous 60 FPS spin:** Calling `ctx.request_repaint()` unconditionally every frame burns laptop battery; only request repaints on animations or channel events.
- **`eframe` persistence breakage:** Changing serde-persisted app state structs across releases silently fails deserialization or resets user preferences unless fields use `#[serde(default)]` or versioned migrations.
- **Blocking inside `update()`:** Any synchronous I/O inside `update()` freezes the entire window.

### Clean code & minimal-surface discipline
- Keep panel drawing functions taking `(&mut ui, &mut DomainState)`; avoid inventing retained-mode widget hierarchies on top of an immediate-mode library.

---

## 7. Rune (Native Rust GPU UI for Desktop, Mobile & Web — OpenCode Desktop v2.6.0)

*Target fit:* Pre-release, standalone MIT native GPU-rendered Rust UI ([anomalyco/rune](https://github.com/anomalyco/rune)) for apps whose UI is written in Rust and must run natively (Metal / DX12 / Vulkan, CPU fallback) and, experimentally, in the browser (WebAssembly + WebGPU). Real-world reference: OpenCode Desktop v2.6.0 (Dec 17, 2026), which moved Tauri 2 + SolidJS -> Electron + SolidJS -> native Rust on Rune. *(Framework selection and trade-offs live in Layer 01 `framework_selector.md` and `desktop_migration.md`.)*

### Day-2 maintenance & adding a new feature
- **Dependency:** pin one `dev` git revision for every Rune dependency (`rune = { git = "https://github.com/anomalyco/rune", rev = "<dev rev>" }`); all Rune lines must share the same URL and `rev`. `rune new` scaffolds a project with a pinned revision; `rune dev`, `rune check`, and `rune bundle` cover the dev loop and signed desktop packages.
- **Core model:** app state is a plain Rust struct; a view function `fn view(s: &State, cx: &mut Cx<State>) -> El` builds an element tree (`col()`, `el()`, `text()`) with builder styling, keys, and springs (`.motion(...)`). `rune::run(AppSpec::new(...))` opens the window.
- **Adding a feature:** add state fields, extend the view, and handle input with callbacks such as `.on_press(|s: &mut State| ...)`. Give interactive elements a stable `.key(...)`, `.role(...)`, `.label(...)`, and `.focusable(true)` so accessibility and tests can find them.
- **Testing:** Rune runs headless. Unit tests drive a `Runtime` directly (pointer events, `rt.frame(dt)`, `rt.presented(key)`); the binary can render scenes to PNG (`--snap out.png --scene <name>`), dump the element tree, and replay scripted input. Use these for UI regression checks on each OS.
- **Rendering & text:** Settings-style renderer choice (GPU / CPU) and text modes exist in OpenCode; Windfoil GPU outline text is the default on Windows and Linux there. Keep a CPU-rendering smoke test for GPU-less machines and VMs.
- **Web target:** build the same UI for `wasm32`; match `wasm-bindgen-cli` to the locked `wasm-bindgen` version. Browsers without WebGPU fall back to the CPU renderer.
- **Embedded web content:** Rune has no bundled browser. OpenCode puts its built-in browser in an isolated CEF sidecar (`apps/browser-engine`) loaded on demand; plan that sidecar's download, sandbox, and updates separately.

### Real pitfalls & anti-patterns
- **Floating `dev` dependency:** tracking the `dev` branch without a pinned `rev` makes builds change under you; pin and bump deliberately, checking Rune's changelog.
- **Mixed Rune sources:** different git URLs or revisions across Rune dependencies build two copies of Rune or skip patches.
- **Missing accessibility metadata:** custom-drawn controls without roles, labels, and focus are invisible to screen readers; test with VoiceOver, Narrator, and Orca.
- **Treating vendor benchmarks as your baseline:** re-measure startup, memory, and frame pacing on your own app and OS matrix.

### Clean code & minimal-surface discipline
- Keep domain logic in plain Rust modules outside view functions; views read state and emit intent callbacks.
- Prefer `rune-kit` components over custom-drawn widgets unless the design needs them.
