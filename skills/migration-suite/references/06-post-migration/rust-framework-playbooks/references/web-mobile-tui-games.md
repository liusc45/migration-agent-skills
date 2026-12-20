# Web (WASM), Mobile FFI, TUI, CLI & Game Playbooks (Rust)

Curated post-migration implementation and day-2 maintenance playbooks for specialized Rust targets.

---

## 1. Leptos (Reactive Fullstack & SSR Web in Rust)

*Target fit:* Reactive SSR + hydration web apps with end-to-end Rust type safety and `#[server]` RPCs. *(Framework selection lives in Layer 01 `framework_selector.md`.)*

### Day-2 maintenance & adding a new feature
- **Adding a feature:**
  1. Add a `#[server]` async function for backend mutations/queries (compiled out of the WASM client automatically).
  2. Create a `#[component]` using `signal()`, `Memo`, `Resource` (for async reads), and `Action` (for mutations).
  3. Mount the route in `<Routes>` and wrap async reads in `<Suspense>` + `<ErrorBoundary>`.
- **Testing:** Unit-test `#[server]` domain logic as native Rust; verify SSR HTML output with Axum `oneshot` tests.

### Real pitfalls & anti-patterns
- **Dual-target check (mandatory):** Plain `cargo check` misses client WASM breakages — check the actual client target and features. For a project defining a `hydrate` feature, run `cargo check --target wasm32-unknown-unknown --no-default-features --features hydrate` before marking a change green.
- **Version drift (0.6 -> 0.7+):** `create_signal` / `create_memo` / `create_resource` (0.6) became `signal` / `Memo::new` / `Resource::new` (0.7+); check `Cargo.toml` before writing reactive primitives.
- **Hydration mismatches:** Server and client initial render must produce identical DOM structure; never read `window` / `localStorage` or non-deterministic time during initial SSR render without an effect.
- **Leaking server crates into WASM:** Make server dependencies optional in `Cargo.toml`, enable them through the server feature and guard their Rust imports and uses with `#[cfg(feature = "ssr")]` when that feature is named `ssr`.

### Clean code & minimal-surface discipline
- Keep server functions thin wrappers around pure backend modules; do not scatter SQL queries inside UI component files.

---

## 2. UniFFI (Shared Rust Core for Native Swift / Kotlin Apps)

*Target fit:* One shared Rust domain library wrapped for native Swift (iOS) and Kotlin (Android) UIs. *(Framework selection lives in Layer 01 `framework_selector.md`.)*

### Day-2 maintenance & adding a new feature
- **Core rule:** Pick **one** interface-definition strategy per crate — either proc-macros (`uniffi::setup_scaffolding!()`, `#[uniffi::export]`, `#[derive(uniffi::Record)]`, `#[derive(uniffi::Error)]`) or `.udl` files — never mix both inconsistently.
- **Adding a capability:**
  1. Design an **FFI-shaped public API**: coarse-grained methods, owned value records (`String`, `Vec<u8>`, structs/enums), explicit typed error enums, and `Arc<Handle>` objects for stateful engines.
  2. Regenerate Swift/Kotlin bindings via `uniffi-bindgen` as part of a deterministic build script.
  3. Verify at **three boundaries**: Rust unit tests -> generated binding compile check -> minimal Swift/Kotlin consumer smoke test.

### Real pitfalls & anti-patterns
- **Chatty FFI loops:** Crossing FFI per item in a large list destroys performance; batch inputs/outputs into coarse structs or byte buffers.
- **Panics across FFI:** Never panic across the boundary; return typed `Result<T, MyFfiError>` enums.
- **`Send + Sync` bound on objects:** Types annotated with `#[derive(uniffi::Object)]` must be `Send + Sync`; protect internal mutability with `Mutex`/`RwLock` rather than `RefCell`.
- **Async runtime & cancellation:** If exporting `async fn`, declare the runtime explicitly (e.g. `#[uniffi::export(async_runtime = "tokio")]`), and note that cancelling a Swift `Task` or Kotlin coroutine does **not** automatically cancel an already-running Rust future — pass explicit cancellation tokens for long operations.

### Clean code & minimal-surface discipline
- Separate `core` (pure idiomatic Rust) from `ffi` (thin `uniffi` adapter crate) so internal Rust refactors don't break mobile bindings.

---

## 3. Ratatui + Clap (Terminal UIs & Production CLIs)

*Target fit:* Derive-based CLIs (`Clap`) and interactive full-screen terminal UIs (`Ratatui`). *(Framework selection lives in Layer 01 `framework_selector.md`.)*

### Day-2 maintenance & adding a new feature
- **Clap:** Separate CLI parsing (`src/cli.rs`) from core execution (`src/lib.rs`). Support `--json` for machine-readable output, proper exit codes, and unit-test argument parsing with `Cli::try_parse_from([...])`.
- **Ratatui:** Follow an explicit state/event loop (`AppState` -> `handle_event(Event)` including `Event::Resize` -> `draw(&mut Frame)`). Use `ratatui::init()` / `ratatui::restore()` (which installs a panic hook so the user's terminal is never left corrupted in raw mode).
- **Testing:** Render widgets into `ratatui::backend::TestBackend` and assert buffer contents directly without a real TTY.

### Real pitfalls & anti-patterns
- **Corrupted terminal on panic:** Exiting raw mode without a panic hook leaves the user's shell unusable.
- **Blocking the event loop:** Poll terminal events with a timeout and run network/disk I/O on a background thread sending messages over a channel.
- **Mixing `println!` with TUI mode:** Any stray stdout write corrupts the alternate screen; route logs to a file or ring buffer via `tracing`.

### Clean code & minimal-surface discipline
- Keep widget rendering pure (`fn render(frame: &mut Frame, area: Rect, state: &AppState)`) and avoid deep nested layout closures.

---

## 4. Bevy (ECS Real-Time Simulations & Games)

*Target fit:* Data-driven 2D/3D games, simulations, and visualization engines using ECS. *(Framework selection lives in Layer 01 `framework_selector.md`.)*

### Day-2 maintenance & adding a new feature
- **Adding a feature:** Group related components, resources, events, and systems into a dedicated `Plugin` module (`impl Plugin for CombatPlugin`). Register systems with explicit ordering (`.before()` / `.after()` / `SystemSet`) and run conditions (`.run_if(in_state(...))`).
- **Testing:** Spin up a headless `App::new()` with `MinimalPlugins`, add only the plugin under test, spawn fixture entities, call `app.update()`, and assert component/resource state — no GPU or window needed.

### Real pitfalls & anti-patterns
- **Deferred `Commands` visibility:** Entities spawned or components inserted via `Commands` are **not** visible to queries in the same system until `ApplyDeferred` / the next schedule sync point.
- **Fast minor churn (0.15+ Required Components):** Bevy is pre-1.0 with breaking releases (e.g., Required Components replacing many legacy `Bundle` types in 0.15+); pin exact versions and check migration guides before upgrading.
- **Query aliasing panics:** Two `Query` parameters in the same system mutably accessing overlapping components panic at runtime unless disambiguated with `Without<T>` or `ParamSet`.
- **Implicit frame-order bugs:** Systems in the same schedule run in arbitrary parallel order unless constrained with `.chain()` or `SystemSet`.
- **Bloated god-components:** Split data into small, focused components so queries stay narrow and cache-friendly.

### Clean code & minimal-surface discipline
- One feature = one `Plugin` file/module. Do not put game rules in `main.rs`; `main.rs` should only assemble plugins and launch `App::run()`.
