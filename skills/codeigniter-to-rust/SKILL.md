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

Plan-first playbook for moving a CodeIgniter app to Rust. It follows the same contract as `modernize-backend`: measure, challenge, plan, **get user approval**, then execute. Read-only inspection is allowed before approval; creating target code, scaffolding, or running porting CLIs (`rust-anything bridge`/`go`) is not.

## Step 0 — Version Detection (NEVER mix CI3 and CI4)

CI3 and CI4 differ in directory layout, base classes, input handling, sessions, and security APIs. Identify the version from files, record it in the plan, and open only the matching reference.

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

Then build the **public-surface parity judge** before writing Rust:

1. Enumerate the public surface: HTTP routes (including implicit `controller/method/arg` routing), CLI commands, redirects, cookies set, response headers, status codes, JSON shapes (including empty `[]` vs `{}`), validation error bodies, HTML snapshots when views stay server-rendered.
2. Record golden request/response pairs from the PHP app (anonymized fixtures, no real customer data).
3. Define the comparison rules: exact match for status, redirects and JSON structure; normalized match for timestamps, CSRF tokens, session IDs and nonces.
4. The judge is the arbiter for every later phase: a route is "ported" only when the judge passes on it.

## Step 2 — Mandatory Target Stack + Counter-Proposal

Always present a concrete target **and** at least one genuine counter-proposal:

| Option | Choose when | Trade-offs |
| --- | --- | --- |
| **Rust Axum + SQLx + Tower** (primary) | CI apps over existing legacy schemas; need explicit control of SQL, sessions and middleware order | Most explicit; you wire auth, sessions, validation and templates yourself. Compile-time checked queries need a live DB or offline cache (`cargo sqlx prepare`). |
| **Rust Loco.rs** (alternative) | SaaS-style app wanting batteries included (ORM via SeaORM, migrations, background workers, mailers, auth scaffolding) | Faster start, more framework conventions; less direct control over legacy schema quirks. |
| **Optimize in place** (counter-proposal) | Baseline shows DB or config bottlenecks, small team, low traffic | Upgrade to PHP 8.3/8.4 + FrankenPHP or PHP-FPM with OPcache/JIT, fix indexes and N+1, and upgrade CI3 -> CI4 if on CI3. Lowest risk and cost; keeps PHP ops. |
| **Hybrid strangler-fig** | Only measured hot paths hurt, or a big-bang rewrite is too risky | Keep CI as control plane behind Caddy/Nginx; move routes to Rust one at a time (see reference). |

Include a rough cost model: engineering time, ramp-up in Rust, hosting change, and payback period versus measured gain.

## Step 3 — 4-Bucket Paradigm Gap Plan & User Gate

Inventory every CI module (controllers, models, libraries, helpers, hooks/filters, views, CLI commands, cron jobs, third-party packages) and classify each:

| Bucket | Meaning | Plan requirement |
| --- | --- | --- |
| **1. Direct 1:1** | Same contract in Rust (routes, CRUD queries, JSON responses) | Port faithfully; lock with parity tests. |
| **2. Idiomatic redesign** | Same intent, different model (`get_instance()` -> `AppState`, hooks/filters -> Tower layers, model callbacks -> explicit services) | Redesign; record an ADR. |
| **3. Gap needing exit decision** | No Rust equivalent (CI view libraries, third-party HMVC add-ons, Ion Auth, PHP-only packages, server-rendered admin themes) | Never drop or stub silently; user picks an exit: replace, keep in PHP behind the strangler, or deprecate. |
| **4. Target-native gain** | Rust removes old code (compile-time SQL checks, typed config, no per-request bootstrap) | List under "What NOT to port" for confirmation. |

**User gate:** deliver the inventory with detected version, baseline, parity judge definition, target + counter-proposal, four-bucket matrix, data/session coexistence plan, and security notes. **Stop and wait for explicit user approval. NO code migration until the user approves the plan.** After approval, freeze the translation rulebook (naming, error mapping, date/decimal formats, session strategy); change it only with user agreement.

## Reference routing

| Need | Read |
| --- | --- |
| Source is **CI3** (incl. HMVC, hooks, `ci_sessions`, `form_validation`) | [references/ci3-to-rust.md](references/ci3-to-rust.md) |
| Source is **CI4** (Filters, Entities, Shield, Services, Spark, Events) | [references/ci4-to-rust.md](references/ci4-to-rust.md) |
| Rollout, coexistence, security audit, cutover | [references/strangler-and-parity.md](references/strangler-and-parity.md) |

After approval, execute in verified waves, run the parity judge and security checks per wave, and finish with a Go/No-Go decision before any cutover. Deploys, DNS and proxy changes in production are done only by the user.
