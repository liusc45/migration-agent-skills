# migration-agent-skills

**Suite version: v6.3.0** — two-phase pass-by-pass IR port with Rust arena/hot-path idioms (`rust-go-design-patterns`, brief note in `paradigm-migration-planner`), corpus-first parity with runtime conformance and an explicit intentional-divergence rule (`parity-and-shadow-testing`), and a dual-repo synchronized mirror pattern (`deprecation-and-migration`); v6.2.1 — VB playbook §15 enterprise VB6 + SQL Server checks (multi-COM `.vbg`/`.vbp` graph, late-bound ProgID activation, `Implements` frameworks, VB <-> SP call map, DDL completeness, tenant scoping, Win32 `Declare` inventory, in-house OCX, proprietary reports, repo noise, mixed encodings, services/automation) plus enterprise security red flags; v6.2 — Visual Basic (VB6/VBA/VB.NET) + Microsoft database (MS Access, SQL Server/T-SQL) playbook (`vb_microsoft_db_migration.md`) with Etapa 0 detection markers and a 1b routing row; v6.1 — Etapa 0 citation-content gate: critical `[file:line]` citations (config, auth/secrets, security boundaries, entrypoints) must match the cited line's content, checked with the zero-dependency `skills/modernize-backend/scripts/verify_citations.py`. v6 — GPUI as the advanced native desktop option alongside the default Tauri v2 + Vite+ (`vp`) + Bun; brownfield-first detection of existing Nginx/ingress, Kubernetes/Helm and CI pipelines with in-place modification; a dedicated editable Helm reference; a one-command three-container CI matrix (Debian 13+ trixie, Ubuntu 26.04+ LTS, Alpine 3.25+ musl); a before/after OpenTelemetry + `oha`/`k6` performance gate; greenfield multi-stage Dockerfiles with Caddy + Coraza WAF + CrowdSec; and Vite+ (`vp`) + Bun for frontend CI steps.

Use [`migration-suite`](skills/migration-suite/SKILL.md) to decide what to migrate, what to keep, and how to prove that behavior survives the change. It works across applications, libraries, desktop clients, pipelines and data migrations. **One registered skill routes 24 bundled playbooks across six layers.**

```bash
npx skills add liusc45/migration-agent-skills --skill migration-suite
```

Open the target repository and paste the prompt below. The first response should be a plan for review. Implementation and production cutover require separate decisions.

## Quick-Start Prompt / Prompt listo para usar

```text

0. Etapa 0 — Cartografía. Usa migration-suite en este repositorio. Trabaja en modo de solo
   lectura con las capas 01 y 02. Antes de medir la línea base, documenta tres pilares.
   a) Detección de framework. Identifica la pila y las versiones desde manifiestos, archivos
      de bloqueo, puntos de entrada y configuración. Cita [file:line] en la tabla de detección
      y úsala para elegir la guía de la pila.
   b) Acoplamiento y mapa de cortes. Rastrea en el código llamadas, importaciones, sesiones,
      estado compartido y responsables de tablas y transacciones. No deduzcas límites por carpetas.
      Mide el acoplamiento aferente (Ca) y eferente (Ce) por unidad. Por frontera, cuenta
      llamadas cruzadas, tablas compartidas, claves foráneas cruzadas, ciclos y transacciones
      compartidas. Marca «unknown — measure X» si faltan datos.
      Justifica cada corte con un diagrama Mermaid y una tabla, o demuestra por qué conviene
      mantener un monolito modular.
   c) Contratos de datos. Para cada frontera, identifica un único responsable por tabla,
      accesos actuales y futuros, esquemas tipados, consistencia, transacciones, versionado
      y prueba de paridad. Si se mantiene el monolito, define contratos internos.
   Registra la etapa en JSONL con stage "00-cartografia". Abre el plan con estos resultados
   y deriva de ellos el plan por servicio. Si rechazo el mapa, vuelve a la Etapa 0.
1. Reutiliza la evidencia de la Etapa 0. Revisa esquemas, pruebas y CI y describe un flujo
   real por componente. Diagnostica límites, dependencias, tablas, transacciones, acoplamiento
   y ejecución síncrona o asíncrona. Cita dos [file:line] distintos por conclusión arquitectónica.
2. Ordena por impacto medido. Indica fuente, periodo y carga para tráfico, p99, CPU/RAM,
   incidentes y frecuencia de cambios o métricas equivalentes. Explica cómo medir lo que falte.
   Descarta la reescritura total si faltan métricas críticas o si el 20 % o menos de los
   componentes concentra al menos el 80 % del problema.
3. Recomienda una pila concreta. Compara Rust puro o ligero con un framework integrado
   equivalente y adapta la comparación al dominio. Incluye una contrapropuesta viable,
   optimización local o migración gradual, costes y qué dato cambiaría tu decisión.
   Evalúa 2–3 funcionalidades a 12–24 meses e identifica las hipotéticas.
4. Clasifica cada capacidad como equivalencia directa, rediseño idiomático, brecha sin
   equivalente o ventaja nativa que permite retirar código. Propón ADR breves, un responsable
   por oleada, pruebas de paridad y seguridad, y umbrales de éxito y reversión.
   Deriva el grafo estático de las aristas de la Etapa 0 con [file:line] por arista. Ordena
   primero las unidades y luego sus módulos, desde las hojas y respetando las dependencias.
   Añade «Casos límite no cubiertos — pruebas manuales antes del cambio». Detalla escenario,
   motivo, [file:line], pasos, resultado esperado, responsable y estado. Incluye por frontera
   la consistencia entre servicios, los fallos parciales y las diferencias de versión.
   En cada etapa emite JSONL con stage, file, line, error_type, status y detail. Usa una línea
   por hallazgo y una de resumen. Muéstralo en el chat antes de la aprobación y después
   añádelo a migration_log.jsonl. Sin registro, la etapa queda incompleta.
   DETENTE y espera mi aprobación explícita del plan completo, las brechas y los retiros.
   Hasta entonces, no escribas archivos, crees prototipos ni abras ejecutores.
5. Tras la aprobación, registra el alcance y elige una ruta por oleada. Para Rust usa
   rust-anything, migrate-to-rust o rust-framework-playbooks según el trabajo. Valida la prueba
   de comparación contra el original. Mantén módulos simples, documenta contratos y comenta
   solo el porqué. Pide confirmación entre oleadas salvo acuerdo previo.
6. Haz caso al compilador. En Rust manda rustc. Ejecuta cargo fmt --check,
   cargo check --workspace --all-targets, cargo clippy --workspace --all-targets -- -D warnings
   y cargo test --workspace. Muestra comandos, códigos de salida y resultados. Si falta o falla
   una prueba obligatoria, detente hasta que pase. Corrige la causa sin ocultar avisos con
   #[allow(...)], usar .unwrap() o .expect() en rutas falibles ni abusar de .clone().
   En otras pilas usa las herramientas equivalentes.
7. En la capa 04 demuestra paridad, efectos secundarios, rendimiento, seguridad y reversión.
   Detente si faltan pruebas, hay diferencias sin explicar, quedan registros fail o blocked
   sin resolver, o hay casos manuales que no hayan pasado ni cuenten con mi aceptación explícita.
   Exige cero hallazgos críticos o altos abiertos y mi autorización para el cambio de sistema.
   No despliegues. Tras la transición, entrega modernization_report.md con resultados, reversión,
   registro JSONL, estado final de los casos límite y guía de mantenimiento. Usa la capa 06
   para cambios en Rust con pruebas por funcionalidad y la 05 para incidentes y lecciones.
```

## How the suite routes work

The [manifest](suite.manifest.yaml) defines membership. The [router](skills/migration-suite/SKILL.md) controls approval and precedence. Each index below describes when to open its playbooks. The agent loads only what the current step needs.

| Layer | Count | Bundled playbooks |
| --- | ---: | --- |
| [`01-planning`](skills/migration-suite/references/01-planning/INDEX.md) | 4 | `modernize-backend`, `codeigniter-to-rust`, `spring-boot-to-rust`, `paradigm-migration-planner` |
| [`02-architecture-and-data`](skills/migration-suite/references/02-architecture-and-data/INDEX.md) | 5 | `system-icd-and-rfc`, `database-migrations`, `deprecation-and-migration`, `working-with-legacy-code`, `rust-go-design-patterns` |
| [`03-executors`](skills/migration-suite/references/03-executors/INDEX.md) | 7 | `migrate-to-rust`, `rust-anything`, `go-anything`, `go-modernize`, `go-test-quality`, `go-ci`, `ci-cd-and-automation` |
| [`04-verification-and-security`](skills/migration-suite/references/04-verification-and-security/INDEX.md) | 5 | `parity-and-shadow-testing`, `contract-testing`, `migration-security-review`, `security-audit`, `benchmark-checklist` |
| [`05-learning-and-principles`](skills/migration-suite/references/05-learning-and-principles/INDEX.md) | 2 | `postmortem-writing`, `correct` |
| [`06-post-migration`](skills/migration-suite/references/06-post-migration/INDEX.md) | 1 | `rust-framework-playbooks` |

### Etapa 0 — Cartografía (mandatory, read-only, first)

Follow the [Cartografía contract](skills/modernize-backend/references/cartografia.md) before measuring the baseline. Log the findings under `stage: "00-cartografia"`.

- **Framework detection.** Cite version evidence from manifests, lockfiles, entry points and configuration. Use the table to select the stack playbook.
- **Code-traced coupling and cut map.** Measure fan-in and fan-out per unit. Trace calls, shared state, tables, foreign keys, cycles and transactions across boundaries. Justify each cut or show why a modular monolith is safer or cheaper.
- **Data contracts.** For each seam, name one owner per table and specify access paths, typed schemas, consistency, versioning and parity checks. Keep contracts internal for a modular monolith.

This package opens the single plan submitted for approval. It defines the architecture, orders execution waves by dependency and guides cutover, rollback and manual testing.

### Five mandatory rules

1. **Diagnose with evidence.** Trace the five dimensions in the [architecture table](skills/modernize-backend/SKILL.md). Require two distinct `[file:line]` citations per claim. Keep existing boundaries unless a measured bottleneck justifies changing them.
2. **Prioritize measured impact.** Compare components under the same workload and time window. Replace irrelevant HTTP metrics with measures such as frame pacing, queue delay or build time. Record missing evidence as `unknown — measure X`. Block full rewrites when critical data is missing or ≤20% of components account for ≥80% of the problem.
3. **Challenge the stack choice.** Use the [framework selector](skills/modernize-backend/references/framework_selector.md) to compare a thin approach with an integrated equivalent. Give a viable counter-proposal, an in-place or gradual option and conditions that would reverse the decision. Compare delivery and maintenance costs for 2–3 features over 12–24 months.
4. **Keep the change small.** Use domain modules, explicit data flow and public contract docs. Inline comments explain why. Follow the repository’s ADR convention. Otherwise, record non-obvious decisions in 10–20 line ADRs in `DECISIONS.md`. Keep approved rollback mechanisms intact.
5. **Trust the compiler (“hacer caso al compilador”).** [Rust verification](skills/rust-framework-playbooks/references/maintainable-rust.md) requires `rustc` diagnostics through Cargo, `cargo fmt --check`, `cargo check --workspace --all-targets`, `cargo clippy --workspace --all-targets -- -D warnings` and `cargo test --workspace`. Fix root causes. Never silence diagnostics with `#[allow(...)]`, use `.unwrap()` or `.expect()` on fallible runtime paths or clone to dodge borrowing. Record actual results for affected targets. Failed or missing required checks block advancement until they pass.

### Three hard gates

- **Static dependency graph, leaf-nodes-up.** Derive the module graph from the Etapa 0 edge list (imports, DI wiring, manifests and table/FK ownership), cite each edge `[file:line]`, and port leaves first. Impact ranking decides scope; the graph decides order.
- **JSONL stage log.** Every stage emits one JSON object per line with `stage`, `file`, `line`, `error_type`, `status`, `detail`. Print it in chat before approval; append to `migration_log.jsonl` afterwards. Unresolved `fail`/`blocked` lines block the stage.
- **Uncovered Edge Cases — Manual Testing Before Cutover.** Every behavior automation cannot cover gets a scenario, manual steps, expected result, owner and status, and must be `passed` or accepted by the user before cutover.

A stage without all three is not complete.

### Plan and stop for approval

Layers 01 and 02 produce a single read-only assessment that opens with the Etapa 0 package. [Spring Boot](skills/spring-boot-to-rust/SKILL.md), [CodeIgniter](skills/codeigniter-to-rust/SKILL.md), [Visual Basic with Access or SQL Server](skills/modernize-backend/references/vb_microsoft_db_migration.md), and [desktop](skills/modernize-backend/references/desktop_migration.md) guidance supplies stack-specific evidence. Use the common planner for other stacks. A recommendation to keep the system as-is can end the workflow.

The [four-bucket plan](skills/paradigm-migration-planner/SKILL.md) maps each capability once. Preserve direct equivalents with tests, document idiomatic redesigns, propose a bridge, external replacement or retirement for gaps, and list code made redundant by native features. **Wait for explicit approval** before opening Layer 03 or 06, scaffolding or writing code. Record the date, plan version, scope, stack, owners, gap exits, removals and checkpoints. Confirm between waves by default.

### Choose one implementation route per approved wave

| Approved work | Owner |
| --- | --- |
| Supported unit or app port using recorded inputs, bridge and differential checks | Layer 03 `rust-anything` |
| Staged Safe Rust conversion with custom boundaries outside that workflow, such as C/C++ FFI | Layer 03 `migrate-to-rust` |
| Framework-native Rust redesign against the approved contract | Layer 06 [`rust-framework-playbooks`](skills/rust-framework-playbooks/SKILL.md) directly, skipping both porters |
| Go port, existing Go upgrade or Go pipeline | Layer 03 `go-anything`, `go-modernize` or `go-ci` respectively |
| Non-Go pipeline | Layer 03 `ci-cd-and-automation` |
| In-place fixes, other platforms or unsupported tools | Approved repository-native procedure |

Split mixed work into separate waves. All Rust routes share the maintainability checklist. Changes to scope, owner or contract need renewed approval.

### Verify and hand off

Build the comparison harness against the original before porting. In Layer 04, [parity testing](skills/parity-and-shadow-testing/SKILL.md) compares public behavior and side effects. [Migration security review](skills/migration-security-review/SKILL.md) checks transition risks. Add consumer contracts or deeper audits where relevant. Require zero unexplained differences, zero open Critical/High findings, comparable benchmarks, passing checks and rehearsed rollback. Present the go/no-go evidence. **Production cutover requires separate sign-off and stays with the user.**

For day-2 Rust work, start in Layer 06 with the established stack. Follow the [backend](skills/rust-framework-playbooks/references/backend-web.md), [desktop](skills/rust-framework-playbooks/references/desktop-gui.md) or [web, mobile, terminal and games](skills/rust-framework-playbooks/references/web-mobile-tui-games.md) guide. Deliver a tested vertical slice and repeat affected checks. Use Layer 05 for incidents and recurring mistakes.

## Standalone installation

Choose the suite or an individual playbook to avoid duplicate triggers. The [source catalog](skills/) contains only `migration-suite` and its 24 bundled playbooks.

```bash
npx skills add liusc45/migration-agent-skills --list
npx skills add liusc45/migration-agent-skills --skill modernize-backend
```

## Rebuild and validate

Edit source skills and the manifest, then rebuild. The [builder](scripts/build_suite.py) preserves the hand-authored router, renames bundled entry points to `PLAYBOOK.md` and generates the indexes, [bundle notice](skills/migration-suite/NOTICE.md) and licenses. Avoid editing generated copies directly.

```bash
python3 scripts/build_suite.py
python3 scripts/build_suite.py --check
python3 scripts/validate_skills.py
```

The drift check compares generated files with the manifest build. The [validator](scripts/validate_skills.py) checks frontmatter, the 200-line router limit, the three hard-gate markers, the Etapa 0 markers, the pruned-skill guard, nested skill collisions, selected relative links and sensitive content.

## License

Original repository content is covered by [Apache License 2.0](LICENSE). Third-party skills retain their own licenses. See [NOTICE.md](NOTICE.md) and [licenses](licenses/).
