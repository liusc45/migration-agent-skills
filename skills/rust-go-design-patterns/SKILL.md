---
name: rust-go-design-patterns
description: >-
  Choose and apply idiomatic design patterns when designing or porting code to
  Rust or Go, and spot OOP/dynamic-language patterns that must not be translated
  literally. Use when migrating Python, PHP, Java, C#, Ruby, JavaScript or
  TypeScript code to Rust or Go, when deciding how to model state, errors,
  polymorphism, configuration, concurrency or shared state in the target, or when
  reviewing a port that "looks like Java/Python written in Rust/Go". Covers
  Typestate, Newtype, traits and trait objects, extension traits, ownership and
  borrowing patterns, Functional Options, composition, worker pools, context
  propagation, and an anti-pattern table (deep inheritance, mutable singletons,
  reflection DI, exceptions for control flow, monkey patching, dynamic mixins).
license: Apache-2.0
---

# Rust and Go Design Patterns for Migrations

A migration fails quietly when the target code keeps the source language's shape: class hierarchies rebuilt with nested structs, global mutable singletons, exceptions replaced by panics, or reflection-based wiring where the compiler could check the wiring. This skill helps pick the **target-native pattern** for each design problem and records the choice as a design decision.

This is a design aid. It does not decide *whether* to migrate: that belongs to the migration plan (for backends, `modernize-backend`; for any stack, `paradigm-migration-planner`), and its plan-validation gate applies before code changes.

## How to use

1. **List the design problems, not the classes.** For each unit being ported, write what it needs: model a state machine, guarantee an invariant, configure optional behavior, share state, run work concurrently, extend a type, handle errors, inject dependencies.
2. **Find the source pattern** used for each problem (inheritance, singleton, DI container, exceptions, decorators, monkey patching...).
3. **Pick the target pattern** from the tables below, preferring the simplest one that keeps the observable contract.
4. **Check the anti-pattern table.** If the source pattern appears there, redesign instead of translating, and note it in the four-bucket matrix as bucket 2 (idiomatic redesign) with an ADR.
5. **Record decisions** in `DECISIONS.md`: problem, source pattern, chosen target pattern, alternatives rejected, and how parity will be checked.

## Rust patterns

| Problem | Pattern | How it works | Use when | Avoid when |
| :-- | :-- | :-- | :-- | :-- |
| Values must not be mixed up (IDs, units, validated strings) | **Newtype** | `struct UserId(u64);` or `struct Email(String);` with a validating constructor | Domain identifiers, units, validated input | The wrapper adds no invariant and no meaning |
| An operation is only valid in some states (connection open/closed, order paid/shipped) | **Typestate** | Encode state as a type parameter; methods that change state consume `self` and return the new state type | Protocols and lifecycles where misuse should be a compile error | States are data-driven at runtime; use an enum instead |
| Runtime variants with different data | **Enum + match** | One enum with data per variant, exhaustive `match` | Replacing inheritance hierarchies and visitor patterns | Variants must be extended by external crates without changing the enum |
| Shared behavior across types | **Trait** (static dispatch with generics or `impl Trait`) | Define the contract; implement it for each type, including foreign types via your own trait | Polymorphism known at compile time, test doubles | — |
| Heterogeneous collections or plugins chosen at runtime | **Trait object** (`dyn Trait`) | `Box<dyn Trait>` / `&dyn Trait`, object-safe traits | Runtime selection, plugin registries | Hot loops where dynamic dispatch matters (measure first) |
| Add methods to a type you do not own | **Extension trait** | `trait StrExt { fn slug(&self) -> String; }` implemented for `str` | Helpers on std or third-party types, replacing monkey patching | The behavior belongs in the domain type itself |
| Ownership of data and lifetimes | **Ownership / borrowing** | Pass `&T` to read, `&mut T` to modify, move to transfer; return owned values instead of references into temporaries | Every API boundary | Fighting the borrow checker with `Rc<RefCell<T>>` everywhere |
| Shared mutable state | **Ownership of one task + channels**, or `Arc<Mutex<T>>` / `Arc<RwLock<T>>` | Prefer message passing; share locks only for small, clearly owned state | Caches, registries | Using global `static mut` or lazy globals as a default |
| Optional configuration of a builder | **Builder** (`TypeBuilder`) | Chain setters, validate in `build()` | Many optional fields | Two or three fields; use a constructor |
| Errors | **`Result<T, E>` + `?`**, typed errors (`thiserror`-style enums) at library boundaries | Errors are values in the signature | Recoverable failures | `panic!`/`unwrap` for expected failures |
| Resource lifetime | **RAII / `Drop`** | Release in `Drop` | Files, locks, connections, transactions | Side effects that can fail and need reporting (provide an explicit `close`) |
| Unsafe or FFI boundary | **Safe wrapper around minimal unsafe** | Small module, `// SAFETY:` comments, safe public API | PyO3, napi, C bindings | Spreading `unsafe` through business logic |

Default for migrated Rust: `#![forbid(unsafe_code)]` unless a minimal, isolated FFI glue module is approved.

## Go patterns

| Problem | Pattern | How it works | Use when | Avoid when |
| :-- | :-- | :-- | :-- | :-- |
| Many optional settings | **Functional Options** | `func New(opts ...Option) *Server`, each option mutates a config | Constructors with optional parameters | Required parameters (keep them positional) |
| Reuse behavior | **Composition / embedding** | Embed a struct or interface; small interfaces defined by the consumer | Replacing inheritance | Deep embedding chains that recreate class hierarchies |
| Polymorphism | **Small interfaces** (`io.Reader`-style), implicit satisfaction | Accept interfaces, return structs | Test doubles, multiple implementations | Interfaces with one implementation "just in case" |
| Bounded concurrency | **Worker pool** | N goroutines read jobs from a channel, results go to another channel; size the pool | CPU- or IO-bound batches | Unbounded goroutine per item without limits |
| Cancellation, deadlines, request values | **Context propagation** | `ctx context.Context` as first parameter through the call chain | Every request path, RPC, DB call | Storing context in structs or passing `nil` |
| Errors | **Returned `error` + wrapping** (`fmt.Errorf("...: %w", err)`), `errors.Is`/`errors.As`; handle errors first with early return | Errors are values | Recoverable failures | `panic`/`recover` as exceptions; panic only for impossible states and `Must*` at init |
| Shutdown | **Graceful shutdown** | `signal.NotifyContext` for SIGINT/SIGTERM, `Shutdown(ctx)` with a deadline, drain workers and close resources before exit | Servers and consumers | Killing goroutines without draining |
| Resource lifetime | **`defer`** | `defer f.Close()` right after the error check, also for `rows`, `resp.Body` and cancel funcs; use `runtime.AddCleanup` (1.24+), not `SetFinalizer`, as a safety net only | Files, locks, rows | Long loops (close explicitly per iteration); write/flush handles where the close error matters (return it) |
| Outbound calls | **Timeout + bounded retry** | `context.WithTimeout` on every external call; retries back off with `select` on `ctx.Done()` and re-check `ctx.Err()` between attempts | HTTP, DB, RPC clients | Default clients with no deadline |
| Large result sets | **Streaming / iterators** | `iter.Seq2` (1.23+) or an encoder writing per row; fixed-size channel pools for scarce resources | Exports, migrations of big tables | Loading millions of rows into a slice (OOM) |
| Data pipelines | **Channels + `select`**, or plain loops | Fan-in/fan-out, timeouts with `select` | Streaming stages | Channels where a function call or slice is enough |
| Constructor and init | **Explicit constructors, no `init()`** | `NewX(deps)` returns `(*X, error)`; `init()` cannot fail, runs in filename order and runs before tests | Replacing global DB handles and Python/PHP module-level setup | Immutable package-level values (compiled `regexp.MustCompile`, `//go:embed` assets) |
| Enums | **Typed constants with `iota`** | `type Status int`; start real values at 1 and reserve 0 as `Unknown`, so a zero value never passes as a valid member | Closed sets of values | Expecting exhaustiveness checks like Rust enums |

## Anti-patterns when migrating from OOP or dynamic languages

Each row is normally bucket 2 (idiomatic redesign). Keep the observable behavior; change the structure.

| Source pattern (Python, PHP, Java, C#, Ruby, JS/TS) | Why a literal port hurts | Rust replacement | Go replacement |
| :-- | :-- | :-- | :-- |
| Deep class inheritance / abstract base classes | No classes; behavior gets duplicated or forced into trait defaults | Enum for closed variants; trait + composition for shared behavior | Small interfaces + embedding |
| Mutable singleton / global registry | Hidden shared state, data races, hard tests | Pass dependencies explicitly; `Arc<T>` owned by `main`; avoid `static mut` | Pass a struct with dependencies; package-level vars only for immutable values |
| Dependency injection by reflection / annotations | Runtime wiring errors, opaque startup | Constructor injection with generics or trait objects | Constructor injection with interfaces |
| Exceptions for control flow | No exceptions; panics abort and are not for flow | `Result` / `Option` with `?` | Return `error`; sentinel or typed errors |
| Checked vs unchecked exception hierarchies | Lost in translation | Error enums per boundary | Wrapped errors with `errors.Is` |
| Monkey patching / open classes | Not supported; breaks reasoning | Extension traits | Wrapper types or helper functions |
| Decorators / metaclasses changing behavior | Implicit behavior invisible at call sites | Explicit wrappers, middleware functions, macros only when justified | Explicit wrappers / middleware (e.g. HTTP middleware) |
| Dynamic typing, duck typing, `Any`/dicts as records | Loses compile-time checks, the main gain of the target | Structs, enums, newtypes; `serde` at boundaries | Structs with explicit types; decode JSON into structs |
| Getters/setters on every field, JavaBean style | Boilerplate without invariants | Public fields unless an invariant needs a method | Exported fields unless an invariant needs a method |
| Null / `None` everywhere | Null pointer bugs | `Option<T>` | Pointers or zero values only where meaningful; explicit `ok` flags |
| Thread-unsafe lazy caches, module-level mutables | Races under concurrency | `OnceLock`/`LazyLock` for immutable init; mutex or channels for mutation | `sync.Once`; mutex-protected maps |
| ORM entities passed through all layers | Couples domain to persistence | Domain types separate from DB rows; map at the boundary | Same: domain structs separate from persistence models |
| Interfaces with dozens of methods | Hard to mock, hidden coupling | Split traits by responsibility | Small consumer-defined interfaces |
| Async everywhere without need (or callbacks) | Complexity, cancellation bugs | Async only for IO concurrency; otherwise sync | Goroutines with context and bounded pools |

## Two-phase pass-by-pass port (compilers, transformers, engines, pipelines)

When porting a system built as an IR plus a sequence of passes, separate **behavioral parity** from **native integration**:

1. **Phase 1 — pass-by-pass port.** Keep the same IR, pass pipeline, pass order, algorithms and error/diagnostic names, so every output can be compared pass by pass against the legacy implementation. Redesign only the data layout for Rust:
   - **Arenas + integer indices** instead of graphs of references (`Rc<RefCell<T>>`, parent/child pointers): nodes live in an arena and edges are typed indices (newtypes).
   - **Iterative worklists** instead of recursion whose depth grows with input size, so large inputs cannot overflow the stack.
   - **`bitflags`** for cheap pass or feature gates instead of many boolean fields or string lookups.
   - **No cloning of analysis state** across branches or loops; thread one state through and snapshot only where the algorithm truly needs a fork.
   - **Temporary IR stays out of long-lived arenas**: allocate per-pass scratch data in a short-lived arena or buffer that is dropped or reset after the pass.
2. **Phase 2 — remove the bridge.** Once parity is locked on the corpus (see `parity-and-shadow-testing`), integrate natively into the target host, AST or runtime and remove the FFI/plugin serialization bridge kept for compatibility.

Industry example: the React Compiler port from TypeScript to Rust kept the same HIR and pass sequence with arena-based data, reaching about 10x the speed of the Babel plugin on isolated logic; Oxc then integrated it natively on its own AST, reaching about 12–16x.

## Review checklist for a ported unit

- [ ] No class hierarchy reproduced as nested structs with manual "type" flags where an enum or interface fits.
- [ ] No global mutable state introduced to replace singletons.
- [ ] Errors are values in signatures; no panics for expected failures.
- [ ] Domain invariants are encoded in types (newtypes, validating constructors, typestate where useful).
- [ ] Concurrency has ownership, limits and cancellation (context in Go; tasks/channels in Rust).
- [ ] Every redesign from the anti-pattern table has an ADR and a parity check.
- [ ] Go: no `init()` side effects or package-level mutable state; every external call has a timeout and every closeable resource is deferred-closed at acquisition.
- [ ] Architecture is the smallest that fits (flat for small services); domain code has no framework imports and validates at boundaries. Ask the user before imposing clean/hexagonal/DDD layering. Ports & Adapters only when Etapa 0 shows domain logic entangled across ≥2 delivery/storage adapters and an ADR approves; ports are domain-owned traits, adapters sit at the edge, no framework types cross a port.
- [ ] `unsafe` (Rust) appears only in approved, isolated FFI glue with `// SAFETY:` comments.

## References

- [references/pattern_examples.md](references/pattern_examples.md) — short before/after sketches for newtype, typestate, extension traits, functional options, worker pools and context propagation, plus a worked OOP → Rust/Go redesign.
