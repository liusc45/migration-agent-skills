# Desktop & Native GUI Playbooks (Rust)

Curated post-migration implementation and day-2 maintenance playbooks for Rust desktop frameworks.

---

## 1. Tauri v2 (Web UI + Rust Core, Desktop & Mobile)

### When to pick vs alternatives
- **Pick Tauri v2** when migrating from **Electron** or building a desktop (+ iOS/Android) app where the team already has a React/Vue/Svelte/Solid frontend and wants drastic RAM/installer reduction plus a safe Rust backend.
- **Counter-proposal:** Pick **GPUI** or **Slint** if WebView memory/startup overhead is still too high or you need 120 FPS custom GPU rendering without HTML/CSS.

### Day-2 maintenance & adding a new feature
- **Layout:** Keep Rust domain logic in pure modules under `src-tauri/src/` (e.g. `commands/`, `domain/`, `state.rs`), separate from thin `#[tauri::command]` wrappers.
- **Adding a feature (3-step contract):**
  1. Write a pure Rust function + unit test, then expose a thin `#[tauri::command]` returning `Result<T, AppError>` (where `AppError` implements `serde::Serialize`).
  2. Register it in `tauri::generate_handler![...]` inside `src-tauri/src/lib.rs` (using `lib.rs` keeps desktop + mobile entrypoints unified).
  3. Grant the minimum required permissions in `src-tauri/capabilities/*.json` and call it from the frontend via `invoke("cmd_name", { ... })` (or typed bindings via `tauri-specta`).
- **State & async:** Manage shared state with `app.manage(AppState::new())` and `State<'_, AppState>`. Use `async fn` commands for I/O so the main UI thread never freezes.
- **Testing:** Test domain modules with standard `cargo test`; test IPC/window integration with `tauri::test::mock_builder()`.

### Real pitfalls & anti-patterns
- **Tauri v1 patterns in v2:** `tauri.conf.json` `allowlist` is gone in v2 — capabilities under `src-tauri/capabilities/` are mandatory, or plugin calls fail silently/with permission denied.
- **Returning non-serializable errors:** `anyhow::Error` does not implement `Serialize`; define a compact `AppError` enum with `thiserror` + `Serialize`.
- **Serde camelCase mismatch:** Tauri automatically converts Rust `snake_case` parameter names to JS `camelCase` in `invoke()` unless `#[tauri::command(rename_all = "snake_case")]` is set.
- **Over-broad filesystem/shell capabilities:** Never grant `fs:allow-read-text-file` on `**` or unconstrained shell execution; scope every capability to exact paths/commands.

### Clean code & minimal-surface discipline
- Keep IPC payloads coarse-grained and typed; avoid chatty per-keystroke `invoke` loops when local frontend state suffices.
- Never duplicate business rules in both TypeScript and Rust — Rust owns domain invariants; frontend owns view state.

---

## 2. GPUI (GPU-Accelerated Native Desktop — Zed / Discord Phoenix Class)

### When to pick vs alternatives
- **Pick GPUI** (`gpui.rs`, optionally with `gpui-kit` components) when migrating heavy **Electron** apps (chat, IDEs, real-time dashboards) where WebView RAM/latency is unacceptable and you need native GPU rendering across macOS, Windows, and Linux.
- **Counter-proposal:** Pick **Iced** or **Slint** if API stability, smaller learning curve, or embedded targets outweigh Zed-class GPU performance.

### Day-2 maintenance & adding a new feature
- **Core model:** State lives in `Entity<T>` handles managed by GPUI's `App` / `Context<T>`. Views implement `Render` (`fn render(&mut self, window: &mut Window, cx: &mut Context<Self>) -> impl IntoElement`) using Tailwind-like flex/grid builders (`div().flex().gap_2()...`).
- **Adding a view/feature:**
  1. Define a focused state struct + `Render` impl in its own module.
  2. Wire keyboard actions with `actions!(namespace, [DoThing])` and `.on_action(cx.listener(...))`.
  3. Trigger re-renders explicitly with `cx.notify()` after state mutations; emit cross-view events with `EventEmitter` + `cx.subscribe`.
  4. Run blocking/network work on `cx.background_executor().spawn(...)` and hop back to UI via `cx.spawn(async move |this, cx| ...)`.
- **Testing:** Write deterministic UI and state tests with `#[gpui::test]` and `TestAppContext` — simulate clicks, keystrokes, and async tasks without launching a real OS window.

### Real pitfalls & anti-patterns
- **Re-entrant entity borrows:** Updating an `Entity<T>` while another borrow of the same entity is active panics at runtime; keep `entity.update(cx, |state, cx| ...)` closures short and never nest updates on the same entity.
- **Blocking the foreground executor:** Heavy parsing, disk I/O, or HTTP calls on the foreground executor drop frames immediately; move them to `background_executor()`.
- **Fast-moving upstream API:** Pin exact `gpui` / `gpui-kit` versions in `Cargo.toml` and verify against the installed crate docs rather than old blog posts.

### Clean code & minimal-surface discipline
- Decompose UI into small `RenderOnce` stateless components for pure display and reserve `Entity<T>` for components that truly own mutable state or subscriptions.

---

## 3. Dioxus (Single-Codebase Rust UI: Desktop, Web, Mobile & Fullstack)

### When to pick vs alternatives
- **Pick Dioxus** when the team wants React-like ergonomics (`rsx!`, hooks, reactive `Signal<T>`) in 100% Rust across Desktop, Web, and Mobile, optionally sharing backend logic via `#[server]` functions.
- **Counter-proposal:** Pick **Tauri v2** if the frontend is already TypeScript/React, or **Leptos** for SSR-first web apps.

### Day-2 maintenance & adding a new feature
- **Adding a feature:** Create a `#[component]` function taking `ReadSignal`/props, manage local state with `use_signal`, derive state with `use_memo`, and run async calls via `use_resource` or `#[server]` functions.
- **Testing:** Keep business logic outside RSX components so it runs under plain `cargo test`; test component rendering against `VirtualDom`.

### Real pitfalls & anti-patterns
- **Version drift (0.5 -> 0.6 -> 0.7+):** Crate names, asset macros (`asset!()`), router features, and base types changed across minors; always check `Cargo.toml` before writing RSX/router imports.
- **Calling hooks conditionally:** Just like React, `use_signal` / `use_effect` must run in identical order on every render — never inside `if` or loops.
- **Mutating signals inside render:** Writing to a signal synchronously during component body evaluation causes infinite re-render loops; mutate inside event handlers or `use_effect`.

### Clean code & minimal-surface discipline
- Pass narrow values or `ReadSignal<T>` into child components instead of passing a giant global app state struct everywhere.

---

## 4. Slint (Declarative Native Desktop & Embedded UI)

### When to pick vs alternatives
- **Pick Slint** when you want strict separation between declarative UI (`.slint` files) and Rust business logic, fast native rendering, and tiny memory footprint on desktop or embedded devices.
- **License check (mandatory before picking):** Slint is dual-licensed (GPLv3, Royalty-Free with attribution, or Commercial). Confirm the project's license compatibility in an ADR before adopting.
- **Counter-proposal:** Pick **Iced** (MIT) for pure-Rust UI with no dual-licensing constraints.

### Day-2 maintenance & adding a new feature
- **Adding a feature:** Declare properties, callbacks, and layout in `ui/<view>.slint` -> compile via `slint-build` in `build.rs` -> bind callbacks in Rust with `ui.on_<callback>(...)` and push collections via `ModelRc<T>` / `VecModel<T>`.
- **Thread safety:** Update UI from background threads exclusively via `slint::invoke_from_event_loop`, holding only a `Weak<MainWindow>`.

### Real pitfalls & anti-patterns
- **Strong reference cycles:** Capturing a strong `MainWindow` handle inside `on_<callback>` leaks memory; always downgrade with `ui.as_weak()` before moving into closures.
- **Business logic inside `.slint`:** Keep `.slint` strictly declarative (layout, styling, bindings); keep validation, I/O, and domain state in Rust.

### Clean code & minimal-surface discipline
- Keep callback payloads flat structs declared in `.slint` so the UI/Rust boundary stays obvious and small.

---

## 5. Iced (Pure-Rust Elm-Architecture Native Desktop)

### When to pick vs alternatives
- **Pick Iced** for MIT-licensed, pure-Rust native desktop apps (like COSMIC Desktop) where explicit unidirectional data flow (`State -> Message -> update -> view`) prevents state bugs.
- **Counter-proposal:** Pick **egui** for rapid internal tools or **GPUI** for custom ultra-high-density GPU layouts.

### Day-2 maintenance & adding a new feature
- **Check version (0.13 vs 0.14+):** Iced 0.14 changed application builders, `Task` APIs, and widget styling; verify `Cargo.toml` first.
- **Adding a feature:** Add fields to state -> add variants to `enum Message` -> handle transitions + async `Task::perform` in `update` -> render pure widgets in `view(&self)`.
- **Testing:** Because `update(&mut self, msg: Message)` is plain Rust, unit-test state transitions directly without a GPU or display server.

### Real pitfalls & anti-patterns
- **Side effects in `view()`:** `view()` must be pure and cheap; never perform I/O, spawn threads, or mutate state inside `view()`.
- **Unstable widget trees / scroll state:** Changing widget hierarchy conditionally without stable IDs resets focus and scroll positions.
- **Giant monolithic `Message` enum:** Split sub-screens into child `State`/`Message` modules mapped via `.map(Message::SubScreen)` once a screen grows past ~15 messages.

### Clean code & minimal-surface discipline
- Emit one semantic `Message` per user intent rather than low-level plumbing messages for every field mutation.

---

## 6. egui (Immediate-Mode Internal Tools & Dashboards)

### When to pick vs alternatives
- **Pick egui** (`eframe`) for internal tools, debuggers, telemetry visualizers, audio/CAD inspectors, or quick cross-platform utilities (including WASM) where iteration speed beats native OS chrome.
- **Counter-proposal:** Pick **Iced**, **Slint**, or **Tauri v2** for consumer apps requiring rich accessibility, native text/IME polish, or complex theming.

### Day-2 maintenance & adding a new feature
- **Core model:** Implement `eframe::App::update(&mut self, ctx, frame)`. UI is rebuilt each frame from current state; no manual observer wiring.
- **Background work:** Run network/disk work on worker threads communicating via `std::sync::mpsc` / `crossbeam` channels, and call `ctx.request_repaint()` when new data arrives so the UI sleeps at 0% CPU when idle.

### Real pitfalls & anti-patterns
- **ID collisions:** Duplicate labels in the same scope (e.g. multiple "Delete" buttons in a loop) share widget state; wrap dynamic rows in `ui.push_id(item.id, |ui| ...)`.
- **Continuous 60 FPS spin:** Calling `ctx.request_repaint()` unconditionally every frame burns laptop battery; only request repaints on animations or channel events.
- **Blocking inside `update()`:** Any synchronous I/O inside `update()` freezes the entire window.

### Clean code & minimal-surface discipline
- Keep panel drawing functions taking `(&mut ui, &mut DomainState)`; avoid inventing retained-mode widget hierarchies on top of an immediate-mode library.
