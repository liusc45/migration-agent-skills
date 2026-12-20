# Web (WASM), Mobile FFI, TUI, CLI & Game Playbooks (Rust)

Curated post-migration implementation and day-2 maintenance playbooks for specialized Rust targets.

---

## 1. Leptos (Reactive Fullstack & SSR Web in Rust)

### When to pick vs alternatives
- **Pick Leptos** for reactive web apps where the team wants end-to-end Rust type safety (shared DTOs + `#[server]` RPCs), fine-grained reactivity without virtual DOM diffing, and SSR + hydration over Axum/Actix.
- **Counter-proposal:** Pick **Axum + Askama/HTMX** for content/CRUD apps that don't need a WASM client bundle, or **Dioxus** if desktop + mobile targets share the same UI.

### Day-2 maintenance & adding a new feature
- **Adding a feature:**
  1. Add a `#[server]` async function for backend mutations/queries (compiled out of the WASM client automatically).
  2. Create a `#[component]` using `signal()`, `Memo`, `Resource` (for async reads), and `Action` (for mutations).
  3. Mount the route in `<Routes>` and wrap async reads in `<Suspense>` + `<ErrorBoundary>`.
- **Testing:** Unit-test `#[server]` domain logic as native Rust; verify SSR HTML output with Axum `oneshot` tests.

### Real pitfalls & anti-patterns
- **Hydration mismatches:** Server and client initial render must produce identical DOM structure; never read `window` / `localStorage` or non-deterministic time during initial SSR render without an effect.
- **Leaking server crates into WASM:** Gate DB/server dependencies behind `#[cfg(feature = "ssr")]` in `Cargo.toml` or WASM builds fail to compile.

### Clean code & minimal-surface discipline
- Keep server functions thin wrappers around pure backend modules; do not scatter SQL queries inside UI component files.

---

## 2. UniFFI (Shared Rust Core for Native Swift / Kotlin Apps)

### When to pick vs alternatives
- **Pick UniFFI** when migrating mobile business logic (sync engines, crypto, offline DB, parsers, networking) into one shared Rust core while keeping **100% native SwiftUI/UIKit (iOS) and Jetpack Compose/Kotlin (Android)** interfaces.
- **Counter-proposal:** Pick **Tauri v2** or **Dioxus** if the product explicitly prefers one shared UI over native platform UX.

### Day-2 maintenance & adding a new feature
- **Core rule:** Pick **one** interface-definition strategy per crate — either proc-macros (`#[uniffi::export]`, `#[derive(uniffi::Record)]`, `#[derive(uniffi::Error)]`) or `.udl` files — never mix both inconsistently.
- **Adding a capability:**
  1. Design an **FFI-shaped public API**: coarse-grained methods, owned value records (`String`, `Vec<u8>`, structs/enums), explicit typed error enums, and `Arc<Handle>` objects for stateful engines.
  2. Regenerate Swift/Kotlin bindings via `uniffi-bindgen` as part of a deterministic build script.
  3. Verify at **three boundaries**: Rust unit tests -> generated binding compile check -> minimal Swift/Kotlin consumer smoke test.

### Real pitfalls & anti-patterns
- **Chatty FFI loops:** Crossing FFI per item in a large list destroys performance; batch inputs/outputs into coarse structs or byte buffers.
- **Panics across FFI:** Never panic across the boundary; return typed `Result<T, MyFfiError>` enums.
- **Async runtime assumptions:** If exporting `async fn`, declare the runtime strategy explicitly (e.g. `#[uniffi::export(async_runtime = "tokio")]`) so foreign callers don't panic for lack of a Tokio reactor.

### Clean code & minimal-surface discipline
- Separate `core` (pure idiomatic Rust) from `ffi` (thin `uniffi` adapter crate) so internal Rust refactors don't break mobile bindings.

---

## 3. Ratatui + Clap (Terminal UIs & Production CLIs)

### When to pick vs alternatives
- **Pick Clap** (derive API) for every CLI tool, migration runner, or ops utility; add **Ratatui** only when users genuinely need an interactive full-screen dashboard/inspector.
- **Counter-proposal:** Plain **Clap** with structured `--json` output is easier to script and automate in CI than a TUI.

### Day-2 maintenance & adding a new feature
- **Clap:** Separate CLI parsing (`src/cli.rs`) from core execution (`src/lib.rs`). Support `--json` for machine-readable output and proper exit codes.
- **Ratatui:** Follow an explicit state/event loop (`AppState` -> `handle_event(KeyEvent)` -> `draw(&mut Frame)`). Use `ratatui::init()` / `ratatui::restore()` (which installs a panic hook so the user's terminal is never left corrupted in raw mode).
- **Testing:** Render widgets into `ratatui::backend::TestBackend` and assert buffer contents directly without a real TTY.

### Real pitfalls & anti-patterns
- **Corrupted terminal on panic:** Exiting raw mode without a panic hook leaves the user's shell unusable.
- **Blocking the event loop:** Poll terminal events with a timeout and run network/disk I/O on a background thread sending messages over a channel.
- **Mixing `println!` with TUI mode:** Any stray stdout write corrupts the alternate screen; route logs to a file or ring buffer via `tracing`.

### Clean code & minimal-surface discipline
- Keep widget rendering pure (`fn render(frame: &mut Frame, area: Rect, state: &AppState)`) and avoid deep nested layout closures.

---

## 4. Bevy (ECS Real-Time Simulations & Games)

### When to pick vs alternatives
- **Pick Bevy** for data-driven 2D/3D games, interactive simulations, or visualization engines where Entity-Component-System (ECS) parallelism and modular `Plugin` composition pay off.
- **Counter-proposal:** Pick **egui** or a minimal **wgpu** loop for simple 2D tools that don't need an ECS world or asset pipeline.

### Day-2 maintenance & adding a new feature
- **Adding a feature:** Group related components, resources, events, and systems into a dedicated `Plugin` module (`impl Plugin for CombatPlugin`). Register systems with explicit ordering (`.before()` / `.after()` / `SystemSet`) and run conditions (`.run_if(in_state(...))`).
- **Testing:** Spin up a headless `App::new()` with `MinimalPlugins`, add only the plugin under test, spawn fixture entities, call `app.update()`, and assert component/resource state — no GPU or window needed.

### Real pitfalls & anti-patterns
- **Query aliasing panics:** Two `Query` parameters in the same system mutably accessing overlapping components panic at runtime unless disambiguated with `Without<T>` or `ParamSet`.
- **Implicit frame-order bugs:** Systems in the same schedule run in arbitrary parallel order unless constrained with `.chain()` or `SystemSet`.
- **Bloated god-components:** Split data into small, focused components so queries stay narrow and cache-friendly.

### Clean code & minimal-surface discipline
- One feature = one `Plugin` file/module. Do not put game rules in `main.rs`; `main.rs` should only assemble plugins and launch `App::run()`.
