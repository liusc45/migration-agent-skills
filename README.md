# migration-agent-skills

Curated agent skills for modernizing backends and migrating them to **Rust** or **Go**, bundled with the **pstack** engineering workflow. Every skill lives in `skills/<skill-name>/SKILL.md`, so it works with [`npx skills`](https://github.com/vercel-labs/skills).

## Install

### Recommended minimal profile (migration core)

```bash
npx skills add liusc45/migration-agent-skills \
  --skill modernize-backend --skill paradigm-migration-planner --skill migrate-to-rust --skill rust-anything \
  --skill go-anything --skill golang-modernize --skill go-modernize --skill go-test-quality --skill go-ci \
  --skill how --skill why --skill architect --skill blast-radius \
  --skill benchmark-checklist --skill tdd --skill interrogate --skill principle-prove-it-works
```

### Full pack (includes all 60 pstack skills)

```bash
# Everything in this repo
npx skills add liusc45/migration-agent-skills

# List what the repo offers without installing
npx skills add liusc45/migration-agent-skills --list
```

Each skill folder is self-contained: `modernize-backend` links to other skills by name and by absolute GitHub URL, so installing it alone leaves no broken relative links.

Optional CLIs used by the skills:

```bash
npm install -g rust-anything                                        # Rust porting CLI
go install github.com/erwin-rs/go-anything/cmd/go-anything@v0.3.0    # Go porting CLI (pinned)
```

## Architecture: four layers

| Layer | Skills | Role |
| :-- | :-- | :-- |
| 1. Orchestration and decision | `modernize-backend`; `paradigm-migration-planner` for non-1:1 planning on any stack | Measure, challenge, classify the four buckets, decide Rust vs Go vs optimize vs do nothing, write the blueprint, run the Plan Validation Gate, Go/No-Go and cutover. |
| 2. Design and architecture | `how`, `why`, `architect`, `blast-radius`, ADRs in `DECISIONS.md` | Understand the current system, design the target, assess blast radius. |
| 3. Executors | `rust-anything`, `migrate-to-rust`, `go-anything`, `golang-modernize`, `go-modernize`, `go-test-quality`, `go-ci` | Run only approved verdicts. `golang-modernize` / `go-modernize` only on Go code already ported and approved. |
| 4. Verification and closure | `benchmark-checklist`, `tdd`, `interrogate`, `principle-prove-it-works`, Go/No-Go and cutover | Prove parity and performance with real output, decide, cut over. |

**Precedence:** `modernize-backend` orchestrates. Its Plan Validation Gate (Stage 0 + Challenge + Stage 1 blueprint validated by the user before any code migration) wins over pstack `principle-never-block-on-the-human`, the "Just do it" autonomy of `poteto-mode` (use its `multi-phase-plan` playbook instead), and `go-anything`'s "take the port through implementation" instruction. Planned compatibility states (strangler proxy, `rust-anything` front door, `scaffold` bindings) are approved architecture, not throwaway compatibility.

## Non-1:1 migration matrix

When source and target differ in paradigm (e.g. Python → Rust, Jenkins → GitHub Actions), `modernize-backend` classifies every source capability into four buckets before designing code. Details: [`skills/modernize-backend/references/paradigm_gap_planning.md`](skills/modernize-backend/references/paradigm_gap_planning.md).

| Bucket | Meaning | Plan requirement |
| :-- | :-- | :-- |
| 1. Direct equivalent (1:1) | Target has a matching construct with the same contract | Port directly and prove parity |
| 2. Idiomatic redesign | Same intent, different paradigm; no line-by-line translation | Extract intent/contract, new design, ADR in `DECISIONS.md` |
| 3. Gap without direct equivalent | Source behavior the target does not support the same way | User approves one exit: hybrid/strangler (FFI/PyO3/service), external service/tool, or deprecate/drop |
| 4. Target-native gains ("what NOT to port") | Target capabilities the source lacked | List old code/infra removed because the target absorbs it |

## Skills

### Core workflow

| Skill | What it does |
| :-- | :-- |
| [`modernize-backend`](skills/modernize-backend/SKILL.md) | Plan-first modernization: baseline, devil's-advocate Challenge, four-bucket matrix for non-1:1 migrations, per-component verdict (keep/optimize, Rust Axum/Loco, hybrid strangler, PyO3, Go, do nothing), blueprint with required contents, user validation gate, cost model, security review, A/B parity, go/no-go and cutover. Orchestrates `rust-anything`, `go-anything`, `migrate-to-rust` and pstack. Derived from Google's `migrate-to-rust` (Apache-2.0). |

### Non-1:1 migration planning (any stack)

| Skill | What it does |
| :-- | :-- |
| [`paradigm-migration-planner`](skills/paradigm-migration-planner/SKILL.md) | Plan migrations that are not 1:1 for any stack (Python → Rust, Jenkins → GitHub Actions, monolith → services): inventory capabilities, classify them into the four buckets, write ADRs, list what NOT to port, and stop at a mandatory plan-validation gate. Examples and templates in its `references/migration_examples.md`. |

### Rust

| Skill | What it does |
| :-- | :-- |
| [`rust-anything`](skills/rust-anything/SKILL.md) | Port TypeScript/JavaScript, Python, C, Go, Ruby, Java, Kotlin, PHP, C#, PowerShell or Swift to Rust one verified unit at a time or as a whole app: profile, bridge, record, diff, bench, gate. Upstream: [erkamyaman/rust-anything](https://github.com/erkamyaman/rust-anything) (MIT). |
| [`migrate-to-rust`](skills/migrate-to-rust/SKILL.md) | Google's staged Safe Rust migration workflow (audit, blueprint, self-healing tests, A/B parity, PGO, infographic), useful for incremental migration and C/C++ FFI. Upstream: [google/skills](https://github.com/google/skills/tree/main/skills/developers/migrate-to-rust) (Apache-2.0). |

### Go

| Skill | What it does |
| :-- | :-- |
| [`go-anything`](skills/go-anything/SKILL.md) | Port or rewrite code in Go with behavior checks against the original: inventory, capture, compare, gate, whole-app plans. Upstream: [erwin-rs/go-anything](https://github.com/erwin-rs/go-anything) (MIT). |
| [`golang-modernize`](skills/golang-modernize/SKILL.md) | Modernize Go code to recent language and standard-library features and idioms. Upstream: [samber/cc-skills-golang](https://github.com/samber/cc-skills-golang) (MIT). |
| [`go-modernize`](skills/go-modernize/SKILL.md) | Go modernization (generics, stdlib migrations, version bumps). Upstream: [eduardo-sl/go-agent-skills](https://github.com/eduardo-sl/go-agent-skills) (MIT). |
| [`go-test-quality`](skills/go-test-quality/SKILL.md) | High-quality Go tests: table-driven, helpers, integration, concurrency and benchmarks. Upstream: go-agent-skills (MIT). |
| [`go-ci`](skills/go-ci/SKILL.md) | Go CI pipelines, security and automation. Upstream: go-agent-skills (MIT). |

### Architecture & pstack

All 60 pstack skills from [cursor/plugins `pstack/`](https://github.com/cursor/plugins/tree/main/pstack) (MIT, Copyright (c) 2026 Lauren Tan), copied unchanged except one link in `poteto-help` that pointed at the pstack README (now points to GitHub). pstack docs, agents and the Benny automation pack are included under [`docs/`](docs/), [`agents/`](agents/) and [`automations/`](automations/) so relative links keep working.

| Group | Skills |
| :-- | :-- |
| Mode & setup | `poteto-mode`, `poteto-help`, `setup-pstack` |
| Understand & design | `how`, `why`, `architect`, `blast-radius`, `figure-it-out`, `in-your-own-words`, `reframe` |
| Build & verify | `tdd`, `interrogate`, `arena`, `swarm`, `benchmark-checklist`, `create-verification-skill`, `maintain-verification-skill`, `create-formal-verification-skill`, `maintain-formal-verification-skill`, `statechart` |
| Review & writing | `correct`, `no-comments`, `no-prose`, `unslop`, `technical-writing`, `typescript-best-practices`, `teach`, `bro` |
| Session & meta | `recall`, `reflect`, `ketchup`, `ketchup-video`, `show-me-your-work`, `sharpen`, `automate-me`, `make-bot-ui` |
| Principles | `principle-attack-the-premise`, `principle-boundary-discipline`, `principle-build-the-lever`, `principle-encode-lessons-in-structure`, `principle-exhaust-the-design-space`, `principle-experience-first`, `principle-explain-the-number`, `principle-fix-root-causes`, `principle-foundational-thinking`, `principle-guard-the-context-window`, `principle-laziness-protocol`, `principle-make-operations-idempotent`, `principle-migrate-callers-then-delete-legacy-apis`, `principle-minimize-reader-load`, `principle-model-the-domain`, `principle-never-block-on-the-human`, `principle-outcome-oriented-execution`, `principle-prove-it-works`, `principle-redesign-from-first-principles`, `principle-separate-before-serializing-shared-state`, `principle-sequence-verifiable-units`, `principle-subtract-before-you-add`, `principle-test-behavior-not-implementation`, `principle-type-system-discipline` |

## Recommended workflow

1. **Plan first (`modernize-backend` Stage 0).** Acquire the repo, check CLI prerequisites, confirm build/run commands, measure the baseline (RSS, CPU, RPS, p50/p95/p99). Use `rust-anything worth-it` / `profile` or `go-anything inventory` for measurement only.
2. **Challenge.** Answer the devil's-advocate questions with evidence: is a migration needed, what is the real bottleneck, is there a cheaper fix?
3. **Blueprint (`modernize-backend` Stage 1).** Verdict per component, four-bucket matrix for non-1:1 pieces, ADRs, unit map from `rust-anything analyze`, architecture with pstack `architect` / `blast-radius`, numeric go/no-go thresholds, rollback per phase. **Stop and get the user's validation before any code migration.**
4. **Port with `rust-anything`, `migrate-to-rust` or `go-anything`** (only approved verdicts, with go-ahead between phases by default):
   - Rust unit: `bridge --end-state <replace|bindings|scaffold>` → `record` → port → `build` → `diff` → `bench` → `gate` → `enable`.
   - Rust whole app: `app record` → `app front-door` → `app wire` → `obligations --check` → `app lift`.
   - Go: `capture` baseline/candidate → `compare` → `gate`; whole apps via `migration-app.json` and `app gate` / `app verify`.
5. **Verify with pstack.** Tests, A/B parity, `benchmark-checklist`, `interrogate` review, `principle-prove-it-works` (show real output), then the modernize-backend Go/No-Go re-challenge.
6. **Cutover to production** only after Go/No-Go = proceed and user approval: shadow/canary, numeric rollback triggers, rehearsed rollback.

## Validation

```bash
python3 scripts/validate_skills.py
```

The same checks run in CI ([.github/workflows/validate-skills.yml](.github/workflows/validate-skills.yml)): YAML frontmatter of every `SKILL.md`, no broken relative links inside `modernize-backend`, and a basic scan for secrets and personal emails.

## License

Repository content written for this collection and `modernize-backend` are under the [Apache License 2.0](LICENSE). Third-party skills keep their upstream licenses (MIT, or Apache-2.0 for `migrate-to-rust`); see [NOTICE.md](NOTICE.md) and [`licenses/`](licenses/).
