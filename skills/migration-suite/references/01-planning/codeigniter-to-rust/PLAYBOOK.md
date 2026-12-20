---
name: codeigniter-to-rust
description: >-
  Use when migrating or planning to migrate a CodeIgniter 3 (CI3) or CodeIgniter 4
  (CI4) PHP application to Rust, including HMVC modules, ci_sessions, CSRF, hooks,
  filters, Shield auth and Spark commands. Detects the CI version first and never
  mixes CI3 and CI4 conventions, measures a baseline and builds a public-surface
  parity judge, compares Rust Axum + SQLx + Tower, Loco.rs and optimizing PHP in
  place (counter-proposal), classifies every CI module into four buckets, and
  stops at a user plan-validation gate before any code migration. Covers
  strangler-fig rollout, shared sessions/DB coexistence, security audit and
  Go/No-Go cutover.
license: MIT
metadata:
  version: "1.0.0"
---

# CodeIgniter (CI3 & CI4) to Rust

> In `migration-suite`, add these stack-specific findings to the shared plan. The router owns the single approval gate and selects one implementation owner per wave. Return parity and security evidence to Layer 04.

Plan-first playbook for moving a CodeIgniter app to Rust. It follows the same contract as `modernize-backend`: measure, challenge, plan, **get user approval**, then execute. Read-only inspection is allowed before approval; creating target code, scaffolding, or running porting CLIs (`rust-anything bridge`/`go`) is not.

## Step 0 — Version Detection (NEVER mix CI3 and CI4)

CI3 and CI4 differ in directory layout, base classes, input handling, sessions, and security APIs. Identify the version from files, record it in the plan, and open only the matching reference.

In `migration-suite`, add CodeIgniter versions to the existing **Etapa 0 — Cartografía** framework detection table. Log them under `stage: "00-cartografia"` and reuse the cut map and data contracts.

| Marker | Version |
| --- | --- |
| `system/core/CodeIgniter.php` and `application/config/config.php` exist | **CI3** |
| `$this->load->model()`, `$this->load->view()`, `$this->input->post()` in app code | **CI3** |
| `application/third_party/MX/` or `application/modules/` (Modular Extensions) | **CI3 + HMVC** |
| `app/Config/App.php` exists, `spark` CLI at project root | **CI4** |
| `namespace App\Controllers;` in controllers | **CI4** |
| `composer.json` requires `codeigniter4/framework` (or `codeigniter4/shield`) | **CI4** |

```bash
for f in system/core/CodeIgniter.php application/config/config.php app/Config/App.php spark; do [ -e "$f" ] && echo "found $f"; done
grep -n 'codeigniter4/framework' composer.json 2>/dev/null
php -r 'require "system/core/CodeIgniter.php";' 2>/dev/null; grep -rn "CI_VERSION" system/core/CodeIgniter.php app/Config/Constants.php 2>/dev/null | head -3
```

If markers conflict (for example a partial CI3 -> CI4 upgrade), stop and report the conflict; inventory both layouts separately and do not assume either convention.

Also record the exact versions: CI core version, PHP version (`php -v`), database engine/version (MySQL/MariaDB/PostgreSQL/SQLite), session driver, and web server (Apache `.htaccess` rewrite rules or Nginx `try_files`), because URL rewriting affects route parity.

## Step 1 — Baseline & Public-Surface Parity Judge

Measure before translating anything:

- **Latency:** p50/p95/p99 per route group (web pages, JSON endpoints, admin), from access logs or a load run (`oha`, `wrk`, k6) against a staging copy with production-like data.
- **Runtime cost:** PHP-FPM worker count and `pm.*` settings, peak RSS per worker, CPU at peak, cold vs warm OPcache.
- **Database:** queries per request (CI profiler, slow query log, `performance_schema`), missing indexes, N+1 patterns in loops over models.
- **Jobs:** crontab entries that call controllers or `spark` commands, queue tables, external integrations.
- **Architecture evidence & prioritization (Rules 1 & 2):** Cite `>= 2` distinct `[file:line]` locations per claim of CI3/CI4 coupling (autoloads, `get_instance()` hotspots, raw SQL in views, shared tables). Uncited claims are `unknown` and block the gate. Prioritize route groups by measured metrics (traffic, p99, CPU/RSS, incident rate, change frequency) before proposing a full rewrite.

Specify the **public-surface parity judge** in the plan. Build and validate it after approval, before writing Rust.

1. Enumerate the public surface: HTTP routes (including implicit `controller/method/arg` routing), CLI commands, redirects, cookies set, response headers, status codes, JSON shapes (including empty `[]` vs `{}`), validation error bodies, HTML snapshots when views stay server-rendered.
2. Record golden request/response pairs from the PHP app (anonymized fixtures, no real customer data).
3. Define the comparison rules: exact match for status, redirects and JSON structure; normalize volatile values only after verifying format, binding, expiry and rejection of invalid tokens.
4. The judge is the arbiter for every later phase: a route is "ported" only when the judge passes on it.

## Step 2 — Mandatory Target Stack + Counter-Proposal

Always present a concrete target **and** at least one genuine counter-proposal:

| Option | Choose when | Trade-offs |
| --- | --- | --- |
| **Rust Axum + SQLx + Tower** (primary) | CI apps over existing legacy schemas; need explicit control of SQL, sessions and middleware order | Most explicit; you wire auth, sessions, validation and templates yourself. Compile-time checked queries need a live DB or offline cache (`cargo sqlx prepare`). |
| **Rust Loco.rs** (alternative) | SaaS-style app wanting batteries included (ORM via SeaORM, migrations, background workers, mailers, auth scaffolding) | Faster start, more framework conventions; less direct control over legacy schema quirks. |
| **Optimize in place** (counter-proposal) | Baseline shows DB or config bottlenecks, small team, low traffic | Upgrade to PHP 8.3/8.4 + FrankenPHP or PHP-FPM with OPcache/JIT, fix indexes and N+1, and upgrade CI3 -> CI4 if on CI3. Lowest risk and cost; keeps PHP ops. |
| **Hybrid strangler-fig** | Only measured hot paths hurt, or a big-bang rewrite is too risky | Keep CI as control plane behind Caddy/Nginx; move routes to Rust one at a time (see reference). |

Compare thin Axum + SQLx and batteries-included Loco.rs against 2–3 features over 12–24 months. Label hypothetical features and state when the counter-proposal wins. Include a rough cost model: engineering time, ramp-up in Rust, hosting change, and payback period versus measured gain.

## Step 3 — 4-Bucket Paradigm Gap Plan & User Gate

Inventory every CI module (controllers, models, libraries, helpers, hooks/filters, views, CLI commands, cron jobs, third-party packages) and classify each using the canonical **four-bucket methodology** in `paradigm-migration-planner` (do not duplicate its rules here). CodeIgniter-specific examples:

- **Bucket 1 (Direct 1:1):** CRUD queries, routes, JSON responses, status codes — lock with parity tests.
- **Bucket 2 (Idiomatic redesign):** `get_instance()` -> `AppState`, hooks/filters -> ordered Tower layers, model callbacks -> explicit domain functions — draft a 10–20 line ADR using the existing convention or `DECISIONS.md`.
- **Bucket 3 (Gap needing exit decision):** CI view libraries, third-party HMVC add-ons, Ion Auth, PHP-only packages, server-rendered admin themes — never drop or stub silently; user picks replace, keep in PHP behind the strangler, or deprecate.
- **Bucket 4 (Target-native gain):** compile-time SQL checks, typed config, no per-request bootstrap — list under "What NOT to port" for confirmation.

**User gate:** deliver the inventory with the Etapa 0 package, detected version, baseline, parity judge definition, target + counter-proposal, four-bucket matrix, dependency graph with wave order, uncovered-edge-cases section, JSONL log, data/session coexistence plan, and security notes. **Wait for explicit plan approval before migrating code.** In `migration-suite`, this is the router’s single plan gate. After approval, freeze the translation rulebook (naming, error mapping, date/decimal formats, session strategy); change it only with user agreement.

## Hard Stage-Completion Gates (mandatory — a missing item blocks the gate)

1. **Static dependency graph (leaf-nodes-up).** Before any code is ported, derive the module dependency graph from the Etapa 0 edge list. For CodeIgniter, include `$autoload`, `$this->load->model()`/`library()`, `get_instance()`, HMVC `Modules::run`, CI4 `use` imports and `Config\Services`, shared tables/FKs. Cite each edge `[file:line]`. Order cut units first, then modules inside each unit, topologically: leaves (no in-scope dependencies) first; a module is ported only after its dependencies are ported or bridged by an approved gap exit. Collapse cycles into one wave or break them with an ADR-approved seam. Impact ranking decides scope; the graph decides order.
2. **JSONL stage log.** Every stage emits one JSON object per line with exactly `stage`, `file`, `line`, `error_type`, `status`, `detail` — `null` for inapplicable `file`/`line`, `error_type: "none"` on passes, `status` one of `pass|fail|fixed|blocked|skipped|manual` — and ends with a summary line. Before plan approval print it as a fenced `jsonl` block in chat; after approval append to `migration_log.jsonl`. No log, or unresolved `fail`/`blocked` lines, means the stage is not complete.
3. **Uncovered Edge Cases — Manual Testing Before Cutover.** The plan includes this section: scenario, why automation does not cover it, `[file:line]`, manual steps, expected result, owner, status. Check at least `.htaccess`/`try_files` rewrites, implicit `controller/method/arg` routes, `ci_sessions` coexistence and expiry, CSRF regeneration, hook/filter order, cron-invoked controllers, uploads, encoding and collation, PHP loose-comparison behavior, plus cross-service consistency, partial failure and contract version skew for every cut or bridgeable seam. "None" must list the categories reviewed. Every row must be `passed` or explicitly accepted by the user before cutover.

## Reference routing

| Need | Read |
| --- | --- |
| Source is **CI3** (incl. HMVC, hooks, `ci_sessions`, `form_validation`) | [references/ci3-to-rust.md](references/ci3-to-rust.md) |
| Source is **CI4** (Filters, Entities, Shield, Services, Spark, Events) | [references/ci4-to-rust.md](references/ci4-to-rust.md) |
| Rollout, coexistence, security audit, cutover | [references/strangler-and-parity.md](references/strangler-and-parity.md) |

After approval, execute in verified waves using flat, minimal-surface modules (`rust-framework-playbooks` / `maintainable-rust.md`). Treat the compiler and tests as ground truth (Rule 5): `cargo fmt --check`, `cargo check --workspace --all-targets`, `cargo clippy --workspace --all-targets -- -D warnings`, and `cargo test --workspace` must pass without `#[allow(...)]`, `.unwrap()` or `.expect()` on runtime paths, or `.clone()` spam. Each wave follows the graph order, appends to the JSONL log and updates the edge-case list. Run the parity judge and security checks per wave, and finish with a Go/No-Go decision before any cutover. Deploys, DNS and proxy changes in production are done only by the user.
