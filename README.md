# migration-agent-skills

Curated agent skills for modernizing backends and migrating them to **Rust** or **Go**, bundled with the **pstack** engineering workflow. Every skill lives in `skills/<skill-name>/SKILL.md`, so it works with [`npx skills`](https://github.com/vercel-labs/skills).

## Install

```bash
# Everything in this repo
npx skills add liusc45/migration-agent-skills

# Only specific skills
npx skills add liusc45/migration-agent-skills --skill modernize-backend --skill rust-anything
npx skills add liusc45/migration-agent-skills --skill go-anything --skill golang-modernize

# List what the repo offers without installing
npx skills add liusc45/migration-agent-skills --list
```

Optional CLIs used by the skills:

```bash
npm install -g rust-anything                                   # Rust porting CLI
go install github.com/erwin-rs/go-anything/cmd/go-anything@latest  # Go porting CLI
```

## Skills

### Core workflow

| Skill | What it does |
| :-- | :-- |
| [`modernize-backend`](skills/modernize-backend/SKILL.md) | Plan-first modernization: baseline, devil's-advocate Challenge, per-component verdict (keep/optimize, Rust Axum/Loco, hybrid strangler, PyO3, Go, do nothing), cost model, security review, A/B parity, go/no-go. Integrates `rust-anything`, `go-anything` and pstack. Derived from Google's `migrate-to-rust` (Apache-2.0). |

### Rust

| Skill | What it does |
| :-- | :-- |
| [`rust-anything`](skills/rust-anything/SKILL.md) | Port TypeScript/JavaScript, Python, C, Go, Ruby, Java, Kotlin, PHP, C#, PowerShell or Swift to Rust one verified unit at a time or as a whole app: profile, bridge, record, diff, bench, gate. Upstream: [erkamyaman/rust-anything](https://github.com/erkamyaman/rust-anything) (MIT). |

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

1. **Plan first (`modernize-backend` Stage 0).** Acquire the repo, confirm build/run commands, measure the baseline (RSS, CPU, RPS, p50/p95/p99). Use `rust-anything worth-it` / `profile` or `go-anything inventory` for measurement only.
2. **Challenge.** Answer the devil's-advocate questions with evidence: is a migration needed, what is the real bottleneck, is there a cheaper fix?
3. **Blueprint (`modernize-backend` Stage 1).** Verdict per component, unit map from `rust-anything analyze`, architecture with pstack `architect` / `blast-radius`. **Stop and get the user's validation before any code migration.**
4. **Port with `rust-anything` or `go-anything`** (only approved verdicts):
   - Rust unit: `bridge` → `record` → port → `build` → `diff` → `bench` → `gate` → `enable`.
   - Rust whole app: `app record` → `app front-door` → `app wire` → `obligations --check` → `app lift`.
   - Go: `capture` baseline/candidate → `compare` → `gate`; whole apps via `migration-app.json` and `app gate` / `app verify`.
5. **Verify with pstack.** Tests, A/B parity, `interrogate` review, `principle-prove-it-works` (show real output), then the modernize-backend Go/No-Go re-challenge.

## License

Repository content written for this collection and `modernize-backend` are under the [Apache License 2.0](LICENSE). Third-party skills keep their upstream MIT licenses; see [NOTICE.md](NOTICE.md) and [`licenses/`](licenses/).
