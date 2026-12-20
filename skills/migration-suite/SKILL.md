---
name: migration-suite
description: >-
  Unified plan-first migration and modernization suite for any stack, focused on
  non-1:1 backend and SaaS migrations (Laravel/PHP, Python, Node, Rails, Java,
  .NET <-> Rust and Go) as well as platform, architecture, and data migrations.
  Measures baselines, challenges the premise, selects concrete target frameworks
  with a mandatory counter-proposal, classifies capabilities into four buckets,
  and locks all code executors until the user explicitly approves the plan.
---

# Migration Suite — Unified Plan-First Orchestrator

This is a self-contained, five-layer migration suite. Read only the layer `INDEX.md` and specific playbooks needed for the current phase. **Do not open `references/03-executors/` until the user approves the plan.**

## 1. Execution Contract & Mandatory Plan-First Gate

Progressive loading and the plan-first lock are the **same mechanism**:

1. **Before user approval (Planning & Design ONLY):**
   - You MAY read `references/01-planning/` and `references/02-architecture-and-data/`, plus read-only inspection of the source codebase (configs, dependencies, routes, schemas, tests).
   - You are **FORBIDDEN** from reading `references/03-executors/` or running porting/scaffolding commands (`rust-anything bridge`/`go`, `go-anything` implementation, `migrate-to-rust` porting, or creating target project files).
2. **Required Plan Deliverables (all four must be delivered before the gate):**
   - **Inventory & measured baseline** (or explicit `"unknown — measure X"`; skip RSS/RPS load benchmarks for non-runtime migrations such as CI or infra).
   - **Framework Selector + Mandatory Counter-Proposal:** recommend a concrete target framework (never just a language) and at least **one genuine counter-proposal** with trade-offs in complexity, time, ramp-up, and risk. See [framework_selector.md](references/01-planning/modernize-backend/references/framework_selector.md).
   - **Non-1:1 Four-Bucket Matrix** (classify every capability; no silent drops or stubs).
   - **Architecture, data & security plan:** ADRs, expand-contract DB strategy, contract/parity bar, and blast-radius/threat summary.
3. **Approval Record (unlocks `03-executors/`):**
   Stop and ask the user to validate the plan. Record: **date**, **approved plan version**, **chosen target framework**, **every Bucket 3 gap exit**, **Bucket 4 removals**, and **checkpoint policy** (default: confirm between phases). Only after this approval may you open `references/03-executors/`.
4. **Evidence over claims:** Every migration phase ends with live verification (tests, parity diff, security check, benchmarks) from `references/04-verification-and-security/`.

## 2. Non-1:1 Four-Bucket Matrix (Mandatory for Every Migration)

| Bucket | Meaning | Required Action |
| --- | --- | --- |
| **1. Direct equivalent** | Source capability maps cleanly 1:1 to target | Port faithfully and lock with parity/contract tests. |
| **2. Idiomatic paradigm redesign** | Target achieves the same intent with a different model (e.g. Eloquent Observers -> explicit services/outbox, IoC container -> constructor DI) | Redesign idiomatically; document in an ADR. |
| **3. Gap without equivalent** | No direct drop-in in target (e.g. Laravel Livewire, Horizon UI, custom legacy plugins) | **Never silently drop or stub.** Propose explicit exits (replace, keep in strangler-fig, drop) and require user sign-off. |
| **4. Target-native gain / do NOT port** | Target makes old source code unnecessary (e.g. native async/WebSockets, compile-time SQL/types, built-in retries) | List explicitly under **"What NOT to port"** and get user confirmation. |

## 3. Router by Migration Type

| Migration Type | Phase 1–2 (Before Approval) | Phase 3–5 (After Approval) |
| --- | --- | --- |
| **Backend / SaaS (Python, PHP, Node, Rails, Java, .NET <-> Rust / Go)** | Read [modernize-backend](references/01-planning/modernize-backend/PLAYBOOK.md), plus [spring-boot-to-rust](references/01-planning/spring-boot-to-rust/PLAYBOOK.md) for Spring Boot / JPA / Hibernate -> Axum / SQLx, [framework_selector.md](references/01-planning/modernize-backend/references/framework_selector.md), [paradigm-migration-planner](references/01-planning/paradigm-migration-planner/PLAYBOOK.md), plus `02-architecture-and-data/INDEX.md`. | Open `03-executors/INDEX.md` (`migrate-to-rust`, `rust-anything`, `go-anything`, `go-test-quality`), then `04-verification-and-security/INDEX.md` (`parity-and-shadow-testing`, `migration-security-review`). |
| **PHP / Laravel / CodeIgniter <-> Go / Rust** | Read [laravel_migration.md](references/01-planning/modernize-backend/references/laravel_migration.md), plus [php_to_rust_migration.md](references/01-planning/modernize-backend/references/php_to_rust_migration.md) for PHP, Laravel or CodeIgniter (CI3/CI4) -> Rust (strangler phases, paradigm traps, parity judge), and [codeigniter-to-rust](references/01-planning/codeigniter-to-rust/PLAYBOOK.md) for dedicated CodeIgniter 3/4 -> Rust (version detection, CI3/CI4 mappings, coexistence), and [framework_selector.md](references/01-planning/modernize-backend/references/framework_selector.md). Always compare: **(a) Optimize in place** (Octane/FrankenPHP + OPcache + DB/N+1), **(b) Strangler-fig** (Laravel control plane + Go/Rust hot paths), **(c) Full rewrite** (`Loco.rs`, `Axum + SQLx`, or `Chi + sqlc + River`). | Execute approved wave with `03-executors/`, enforce JSON/422/auth contract parity with `04-verification-and-security/`, and keep one DB schema owner. |
| **Desktop app (Electron, Qt, WPF, WinForms, JavaFX, Swing, Tk)** | Read [desktop_migration.md](references/01-planning/modernize-backend/references/desktop_migration.md) and the desktop rows of [framework_selector.md](references/01-planning/modernize-backend/references/framework_selector.md). Measure the desktop baseline, then compare Tauri v2 / Wails, native or GPU-rendered Rust GUI (including GPUI), and keeping the shell (+ `napi-rs`). | Verify UI parity per OS, pass the `security-audit` desktop/IPC and client-side checks in `04-verification-and-security/`, and keep signed rollback. |
| **Hot-path / compute extraction** | Benchmark baseline first (`modernize-backend`), then compare in-process FFI (`PyO3` / `napi-rs`) vs gRPC/HTTP sidecar in [framework_selector.md](references/01-planning/modernize-backend/references/framework_selector.md). | Use `migrate-to-rust` (`#![forbid(unsafe_code)]` except isolated FFI glue with `// SAFETY:` + ADR) and `benchmark-checklist` + `parity-and-shadow-testing`. |
| **Platform / CI / architecture / data (non-backend)** | Skip RSS/RPS load benchmarks. Use [paradigm-migration-planner](references/01-planning/paradigm-migration-planner/PLAYBOOK.md) + `02-architecture-and-data/INDEX.md` (e.g. monolith -> services, SQL -> document, Heroku -> K8s, or CI like Jenkins -> GitHub Actions as one example). | Open `ci-cd-and-automation` or target infra workflow in `03-executors/`, verify with `blast-radius` and `principle-prove-it-works`. |

## 4. Five-Layer Progressive Index

Open a layer's `INDEX.md` (~20 lines) to pick only the playbooks you need:

1. **Planning & Challenge:** [references/01-planning/INDEX.md](references/01-planning/INDEX.md)
2. **Architecture, Interfaces & Data:** [references/02-architecture-and-data/INDEX.md](references/02-architecture-and-data/INDEX.md)
3. **Executors *(LOCKED until plan approval)*:** [references/03-executors/INDEX.md](references/03-executors/INDEX.md)
4. **Verification, Parity & Security:** [references/04-verification-and-security/INDEX.md](references/04-verification-and-security/INDEX.md)
5. **Learning, Postmortems & Principles:** [references/05-learning-and-principles/INDEX.md](references/05-learning-and-principles/INDEX.md)

## 5. Precedence Rules (Conflict Resolution)

When a bundled playbook conflicts with this orchestrator, **this `SKILL.md` wins**:

| Bundled Playbook / Ecosystem | Potential Conflict | Rule in `migration-suite` |
| --- | --- | --- |
| `go-anything` | Suggests taking a port straight through implementation | **Blocked until plan approval.** Read-only inventory only before the gate. |
| `rust-anything` | `go` / `bridge` commands auto-port or scaffold code | **Blocked until plan approval.** Only `worth-it`/`profile`/`analyze` allowed before the gate. |
| `migrate-to-rust` | Broader `unsafe` allowance or Rust-by-default framing | Challenge the premise first; `#![forbid(unsafe_code)]` default (isolated FFI glue only with `// SAFETY:` + ADR). |
| `pstack` principles | Autonomy rules (e.g. `poteto-mode`, `principle-never-block-on-the-human` — excluded) | **Never bypass the user plan-validation gate** or silently decide Bucket 3/4 exits. |

Attribution and licenses for all bundled playbooks are in [NOTICE.md](NOTICE.md) and [licenses/](licenses/).
