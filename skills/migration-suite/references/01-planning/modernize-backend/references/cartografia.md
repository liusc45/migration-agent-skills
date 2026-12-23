# Etapa 0 — Cartografía (mandatory, read-only, before any migration)

> **Naming.** "Stage 0" in `modernize-backend` and its references always means *Acquisition, Confirmation & Baseline*. This stage is always written **Etapa 0 — Cartografía** (JSONL `stage: "00-cartografia"`, router Phase 0). Order: checkout acquired → Cartografía (static reading only; nothing is built or executed) → Stage 0 confirmation and baseline → Challenge → plan.

Map the system before deciding anything. The output is one **Cartografía package**: framework detection table, existing delivery infrastructure inventory (proxy/ingress, orchestration/packaging, CI/CD), coupling metrics tables, cut map, and data contracts. Inside `migration-suite` the package is the first section of the single plan approval gate. Standalone it is the first section of the blueprint. **Compact Mode (automatic for small repos: <= 15 source files or <= 2 candidate units):** keep 100% of the mandatory content (Etapa 0, Rules 1–4, Stage Challenge, recommendation vs counter-proposal, G1, G2 JSONL, G3 manual tests, Plan Gate), but use concise tables and short bullets (target <= 250–350 lines / <= 20–25 KB), with no repetitive prose or restating the same finding across sections. Wait for explicit approval of the full plan before writing target code, scaffolding or starting per-service execution.

## Evidence rules

1. **Trace code, never folder names.** A directory or namespace is only a hypothesis for a candidate boundary. Confirm or refute it with traced edges.
2. **Full relative path in every citation:** always write `[relative/path/file:line]` from the repository root (e.g. `[src-tauri/src/commands/sales.rs:42]`), never a bare `[file:line]` with only the file name, so automated citation checks resolve each citation unambiguously. One `[file:line]` per edge. At least two distinct `[file:line]` per boundary claim (Rule 1). Before citing any `[file:line]`, verify the exact 1-indexed line with `nl -ba <file>` (or a line-numbered reader); never count lines visually or guess offsets. Before closing any stage — and especially after any reviewer edits `src/*` — re-verify every `[file:line]` citation programmatically: the line is in range, non-empty, and not a `//`, `#` or `/*` comment line instead of the actual code. For an `a-b` range, check only that start `a` and end `b` are in range, non-empty and not comment-only (blank lines inside the range are allowed); exempt audit findings that explicitly quote a blank-line defect.
3. **Dynamic wiring counts.** Follow DI containers, autoload, string-based loaders (`$this->load->model('x')`, facades, `@Autowired`, service locators), event listeners, reflection and routes to their targets. Mark what cannot be resolved statically as `dynamic — lower bound`.
4. **Look where grep stops:** JSON payloads, DB columns read by another module, wire formats, queues, cron entries, feature flags, other languages reading the same tables.
5. Before proposing to cut or remove a surprising coupling, read the commits or PRs that introduced it. Cite what the authors wrote and label your own inference.
6. A missing metric is `unknown — measure X` with the collection method. Never estimate.
7. Read-only: no writes, builds, installs or execution. State the command or tool used for each count.
8. **Citation-content gate (close of Etapa 0, every mode including Compact Mode on large repos).** Structural checks (file exists, line in range, non-empty, not a stray comment) are necessary but not sufficient: a citation can be in range and still point at the wrong line. Before closing Etapa 0, content-verify every **critical** citation — configuration and packaging files (`*.conf`, `*.ini`, `*.toml`, `*.yaml`, `.env*`, systemd units, `debian/`, `setup/`, Docker/Compose/Helm), auth/secrets (passwords, tokens, keys, sessions), security boundaries and entrypoints — by reading the exact cited line range with `nl -ba <file>` and confirming it contains the symbol, key or setting the claim binds to it. Commented-out defaults count as content only when the cited line is itself that comment. Automate it with the zero-dependency checker [`scripts/verify_citations.py`](../scripts/verify_citations.py): `python3 scripts/verify_citations.py <plan.md> --root <repo> --quiet`. It binds each citation to the code span written before it, checks existence, range and blank lines, and reports `CONTENT_MISMATCH` when the bound symbol/key is absent from the cited lines but present elsewhere in the file (with the real line numbers), or when the claim describes a commented default but the cited line is not a comment. For example, if a plan cites a commented default at `[config/app.conf:6]` when line 6 is `db_user = app` and the commented `; admin_passwd = admin` is on line 3, the checker flags `CONTENT_MISMATCH` and suggests the real line. Every `CONTENT_MISMATCH` must be fixed (correct the line or the claim) and the checker rerun until none remain; critical `REVIEW` and `NO_ANCHOR` items must be confirmed manually with `nl -ba` and the result noted in the `00-cartografia` JSONL. Etapa 0 is not closed while a critical citation is unverified.

## Step 1 — Framework detection (guides tracing)

Read manifests and lockfiles (`composer.json`/`composer.lock`, `package.json` + lockfile, `pom.xml`, `build.gradle(.kts)`, `requirements*.txt`/`pyproject.toml`/`poetry.lock`, `Gemfile(.lock)`, `*.csproj`, `*.vbp`, `*.vbg`, `*.vbproj`, `Cargo.toml`, `go.mod`), entrypoints (`index.php`, `artisan`, `spark`, `manage.py`, `main` classes, `Program.cs`, `main.go`) and configs (framework version constants such as `CI_VERSION`, framework config files, CI and Docker images). A lockfile beats a manifest range for the exact version.

| Component / root | Language & runtime version | Framework & exact version | Build / package tool | DB engine & schema owner | Entrypoints | Evidence `[file:line]` | Confidence | Route (phase 1b) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| *(one row per deployable or workspace root)* | | | | | | | `exact` / `range` / `unknown — inspect X` | stack playbook |

Routing: Spring Boot → `spring-boot-to-rust`. CodeIgniter → `codeigniter-to-rust` (CI3 or CI4, never mixed). Laravel → `laravel_migration.md`. Plain PHP / Symfony → `php_to_rust_migration.md`. VB6 / VBA / VB.NET WinForms + MS Access / SQL Server → [vb_microsoft_db_migration.md](vb_microsoft_db_migration.md) §4 for project, form and COM markers (pair with `desktop_migration.md` for desktop targets). Electron / Qt / WPF / JavaFX / Tk → `desktop_migration.md`. Anything else → common diagnosis plus `paradigm-migration-planner`. Stack playbooks' own "Step 0" sections add version-specific rows to this same table; they never produce a second one. Conflicting markers (for example a partial CI3 → CI4 upgrade) are logged `blocked` and reported, not guessed.

**OpenAPI / Swagger input contract.** If the repo ships an OpenAPI/Swagger spec (`openapi.{yaml,json}`, `swagger.*`, generated docs), record it in the detection table as an input contract, but never trust it alone: cross-check every spec path/method, parameter, request/response field and security scheme against the real route registrations, handlers, serializers/DTOs and auth middleware. Report **spec-vs-code drift** in both directions (routes, fields or behaviors in code but undocumented; documented items missing or different in code) with `[file:line]` on both sides in the `00-cartografia` JSONL. Only the reconciled contract may drive later A/B parity or contract tests.

## Step 1b — Existing delivery infrastructure inventory (brownfield-first)

Detect what the repository and its environment **already** use to build, ship and serve the system before any CI, container, proxy or deploy change is proposed. Read-only, with full-path `[relative/path/file:line]` citations; `none found` is a valid result and must be stated explicitly.

| Layer | Detect | Typical markers `[file:line]` | Found (name + version) | Evidence |
| --- | --- | --- | --- | --- |
| Reverse proxy / ingress / edge | Nginx, Apache, HAProxy, Traefik, Envoy, Kubernetes Ingress, Gateway API | `nginx.conf`, `conf.d/*.conf`, `sites-available/`, `.htaccess`, `httpd.conf`, `haproxy.cfg`, `traefik*.{yml,toml}`, `envoy.yaml`, `kind: Ingress`, `kind: HTTPRoute`/`Gateway` | | |
| Orchestration / packaging | Kubernetes manifests, Helm charts, Kustomize, Docker Compose, systemd, existing Dockerfiles | `Chart.yaml`, `values*.yaml`, `templates/`, `kustomization.yaml`, `docker-compose*.yml`, `compose.yaml`, `*.service`, `Dockerfile*`, `Containerfile` | | |
| CI/CD pipelines | GitHub Actions, GitLab CI, Jenkins, Azure Pipelines, Bitbucket Pipelines, CircleCI | `.github/workflows/*.yml`, `.gitlab-ci.yml`, `Jenkinsfile`, `azure-pipelines*.yml`, `bitbucket-pipelines.yml`, `.circleci/config.yml` | | |
| Edge protection & telemetry | Existing WAF (ModSecurity/Coraza, cloud WAF), CrowdSec/fail2ban, metrics/tracing (Prometheus, OpenTelemetry) | WAF configs, collector/agent configs, dashboards | | |

**Rule — modify and extend in place.** After approval, CI, container, Helm/Kubernetes and proxy/ingress changes are made **inside the existing pipeline, charts, manifests and Nginx/ingress configs**: update multi-stage Dockerfiles, health/readiness probes, resource requests/limits for the smaller Rust/Go footprint (from measured baselines), container build/test stages across Debian 13+ (trixie) / Ubuntu 26.04+ LTS / Alpine 3.25+ (musl), and canary/shadow rollout plus rollback steps. Do not replace the existing orchestration or force a new proxy or CI tool. Fresh CI templates and **Caddy + Coraza WAF + CrowdSec** are only the **greenfield / replacement option**, used when no existing proxy/orchestrator/pipeline exists or the user explicitly asks to migrate off Nginx/Apache/etc.; record that as an explicit user decision. Templates and in-place patterns: Layer 03 `ci-cd-and-automation` → `references/rust-go-container-ci-and-deploy.md`; for existing Helm charts use its dedicated `references/helm-charts.md` (audit and edit in place, Helm validation gates). Log each detected layer (or `none found`) in the `00-cartografia` JSONL.

## Step 2 — Traced edge list (single source for G1)

| Edge | From module (unit) | To module (unit) | Kind | `[file:line]` | Crosses seam? |
| --- | --- | --- | --- | --- | --- |
| E1 | | | `call` / `import` / `di` / `table-read` / `table-write` / `fk` / `txn` / `session-state` / `event` | | `no` / `S<n>` |

Group modules into **candidate units** (bounded contexts) by the edges. Give each unit a 3–5 line runtime narrative of one representative operation, input to side effects.

## Step 3 — Coupling metrics

Per candidate unit:

| Unit | Modules | Fan-in Ca (afferent) | Fan-out Ce (efferent) | Instability I = Ce/(Ca+Ce) | Owned tables | Evidence |
| --- | --- | --- | --- | --- | --- | --- |

Per candidate boundary:

| Boundary A↔B | Cross-boundary calls A→B / B→A | Shared tables (who reads / who writes) | Cross-boundary FKs | Circular dependencies | Shared transactions | Shared session / mutable state | Seam class | Evidence `[file:line]` | Method |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |

Counts are distinct static call sites or symbols. Any cell may be `unknown — measure X`.

**Deterministic counting method (same in every pass).** Assign each file to exactly one unit, list the files of unit A and the exported symbols (types, functions, modules, tables) of unit B, strip comments and exclude test files/directories (`test/`, `tests/`, `*_test.*`, `*.spec.*`). Count **distinct referencing lines** in A that name a B symbol through an import/`use`/`require`/include, a qualified call, DI wiring or a table access; each line counts once per boundary and direction. Record the command with the counts (for example `rg -n -w -e '<B symbols>' <A files> --glob '!*test*'` piped through the comment filter) so Pass 1 and Pass 2 must reproduce identical, auditable numbers; explain any difference before the plan gate.

Seam class:

- **clean** — 0 shared transactions, 0 circular dependencies, 0 co-written tables, and calls pass through a few entry symbols.
- **bridgeable** — one writer per shared table (the other side only reads), no shared transaction on a consistency-critical path, and any cycle breaks with one ADR-approved seam.
- **entangled** — any shared write transaction, co-written table or unbreakable cycle. Do not cut.

## Step 4 — Cut map and verdict (splitting is not the default)

```mermaid
flowchart LR
  subgraph U1["U1 catalog (leaf)"]
    products
  end
  subgraph U2["U2 orders"]
    order_service --> order_repo
  end
  U3["U3 inventory"]
  U2 -- "S1 clean: 14 calls, 0 txn, reads products" --> U1
  U2 == "S2 entangled: 8 calls, 1 shared txn orders+stock" ==> U3
```

Nodes are candidate units. Arrows point from dependent to dependency. The label carries seam ID, class, call count and shared transactions. Use a dashed arrow for bridgeable and a thick arrow for entangled. Keep one abstraction level per diagram.

| Seam | Units | Class | Verdict | Measured driver (Rule 2) | Cost of cutting | Strongest counter-argument |
| --- | --- | --- | --- | --- | --- | --- |
| S1 | U2→U1 | clean | `cut` / `keep-in-monolith` / `defer — measure X` | | network hop, consistency, ops | |

**Cut a seam only when all three hold:**

1. Its class is clean or bridgeable.
2. A measured driver names that unit: independent scaling, deploy cadence or change frequency, incident isolation, or team ownership.
3. The added latency, distributed-consistency and operations cost is priced in the Rule 3 comparison.

**Keep a modular monolith** when any seam needed for the split is entangled, when no measured pain is fixed by splitting, when the hot path is chatty across the boundary, or when one team deploys everything together. In that case the same map becomes the module boundaries. Always present "modular monolith with these module boundaries" as the counter-proposal to any split.

Sketch two shapes before recommending one. Prefer the shape where each table and each piece of state has one owner and callers need to know least.

## Step 5 — Data contracts (one per seam, before any split)

| Seam | Provider (owner) → consumer | Owned tables (single owner) | Cross-boundary access today `[file:line]` | Becomes | Schema | Consistency & transactions | Versioning & compatibility | Parity check | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 | U1 → U2 | `products`, `prices` | U2 reads `products` | `sync API` / `event` / `read replica` / `stays in-process` | typed request/response or event payload | was one ACID transaction → saga, outbox, idempotent retry, or kept in one unit | additive-only, version field, old/new combinations that must work | golden pairs, consumer contract test, row checksum | `proposed` |

Under the table, write each schema with field names, types, required/optional, units and formats. Every table has exactly one owning unit. Every cross-seam write names its idempotency key and what happens when it runs twice or the previous run crashed midway. Derive each migration step from current state and apply only the difference, so a rerun is harmless. A seam with no single owner or no consistency answer is `blocked`.

If the monolith stays, write **internal module contracts** instead:

| Module | Public interface (functions/types) | Owned tables | Forbidden imports and how they are enforced | Transaction owner | Check |
| --- | --- | --- | --- | --- | --- |

For the plan, `system-icd-and-rfc` drafts an ICD entry for each cut seam. After approval, complete the entry with errors, limits and SLOs. Keep the same seam ID throughout.

## Step 6 — JSONL log (G2, six fields)

```jsonl
{"stage":"00-cartografia","file":"composer.lock","line":412,"error_type":"none","status":"pass","detail":"framework detection: laravel/framework 10.48.4, PHP 8.2 -> route 1b laravel_migration.md"}
{"stage":"00-cartografia","file":"app/Services/OrderService.php","line":88,"error_type":"shared_transaction","status":"manual","detail":"S2 orders<->inventory: one DB transaction writes orders and stock; seam entangled; review how to keep the transaction in one unit"}
{"stage":"00-cartografia","file":"app/Models/Invoice.php","line":31,"error_type":"none","status":"pass","detail":"S3 billing->orders: cross-boundary FK invoices.order_id; data contract S3 drafted, owner billing"}
{"stage":"00-cartografia","file":null,"line":null,"error_type":"missing_metric","status":"blocked","detail":"S4 cross-boundary calls: unknown — measure with a static call graph over app/Reports"}
{"stage":"00-cartografia","file":null,"line":null,"error_type":"none","status":"pass","detail":"summary: 2 components detected, 5 units, 4 seams (1 cut, 2 keep-in-monolith, 1 blocked), 3 data contracts"}
```

Before approval, emit the log in chat as a fenced `jsonl` block. After approval, append to `migration_log.jsonl`.

An unknown metric on a seam proposed for cutting is `blocked`. On a boundary not proposed for cutting it is `skipped` with the reason. Findings that need a user decision are `manual`.

## Handoffs (zero duplication)

- **Rule 1 / Diagnosis table:** cite rows of these tables; do not re-trace.
- **G1:** the Step 2 edge list is the dependency graph. G1 only adds a `Wave` column: order cut units topologically over cross-seam edges, then modules inside each unit over intra-unit edges, leaves first. Circular dependencies found here are the cycles G1 collapses or breaks.
- **G3:** every cut or bridgeable seam contributes rows: cross-service consistency, partial failure and retry, contract version skew, shared session during coexistence.
- **Three plan levels:** architecture (verdict, seams, contracts, ADRs); execution (unit and module wave order, one owner per unit); operational (per-seam cutover order, expand-contract for moved tables, rollback, G3 rows).
- **Approval:** changing the cut map or any data contract reopens plan approval.

## Applicability

Framework detection always applies. For non-service migrations (CI, infrastructure, data stores) treat pipelines, jobs or datasets as units and mark inapplicable metrics `n/a — reason`.
