# NOTICE — migration-suite

This self-contained skill is deterministically generated from `skills/` via `scripts/build_suite.py` and `suite.manifest.yaml`.
Each bundled third-party skill retains its upstream license; full license texts are included in [`licenses/`](licenses/) and [`LICENSE`](LICENSE).

## Packaging changes applied during build

To allow `npx skills add --skill migration-suite` to install a single skill without nested skill collisions or broken relative links:

1. Every nested `SKILL.md` under `references/` was renamed to `PLAYBOOK.md`, and internal relative Markdown links pointing to `SKILL.md` were updated to `PLAYBOOK.md`.
2. Test and evaluation directories (`tests/`, `test/`, `evals/`, `__pycache__/`) and files matching (`*.test.cjs`, `*.pyc`, `.DS_Store`) were excluded from the bundle.
3. A layer `INDEX.md` was generated for each layer (`01-planning` through `05-learning-and-principles`).

## Bundled skills and upstream attribution

| Layer | Skill | License | Upstream / Copyright |
| --- | --- | --- | --- |
| `01-planning` | `modernize-backend` | [Apache-2.0](LICENSE) | Derivative of google/skills migrate-to-rust (Apache-2.0) |
| `01-planning` | `codeigniter-to-rust` | [MIT](LICENSE) | Original to this repository (CI3/CI4 structure informed by yasserstudio/codeigniter-skills, MIT; no files copied) |
| `01-planning` | `spring-boot-to-rust` | [MIT](LICENSE) | Original to this repository (concepts adapted from ressKim-io/ress-claude-agents rust-from-spring MIT, rewrite-rs/skills port-from-java BSD-3-Clause, full-stack-skills/rust-skills rust-java-migration Apache-2.0, FaridMahmudlu/port-to-rust MIT; no files copied) |
| `01-planning` | `paradigm-migration-planner` | [Apache-2.0](LICENSE) | Original to this repository |
| `01-planning` | `how` | [MIT](licenses/pstack-MIT.txt) | cursor/plugins pstack (MIT, Copyright 2026 Lauren Tan) |
| `01-planning` | `why` | [MIT](licenses/pstack-MIT.txt) | cursor/plugins pstack (MIT, Copyright 2026 Lauren Tan) |
| `01-planning` | `interrogate` | [MIT](licenses/pstack-MIT.txt) | cursor/plugins pstack (MIT, Copyright 2026 Lauren Tan) |
| `01-planning` | `sharpen` | [MIT](licenses/pstack-MIT.txt) | cursor/plugins pstack (MIT, Copyright 2026 Lauren Tan) |
| `02-architecture-and-data` | `architect` | [MIT](licenses/pstack-MIT.txt) | cursor/plugins pstack (MIT, Copyright 2026 Lauren Tan) |
| `02-architecture-and-data` | `hexagonal-architecture` | [MIT](licenses/ecc-MIT.txt) | affaan-m/ECC (MIT, Copyright 2026 Affaan Mustafa) |
| `02-architecture-and-data` | `c4-architecture` | [MIT](licenses/softaworks-agent-toolkit-MIT.txt) | softaworks/agent-toolkit (MIT, Copyright 2026 Leonardo Flores) |
| `02-architecture-and-data` | `documentation-and-adrs` | [MIT](licenses/addyosmani-agent-skills-MIT.txt) | addyosmani/agent-skills (MIT, Copyright 2025 Addy Osmani) |
| `02-architecture-and-data` | `system-icd-and-rfc` | [Apache-2.0](LICENSE) | Original to this repository |
| `02-architecture-and-data` | `api-and-interface-design` | [MIT](licenses/addyosmani-agent-skills-MIT.txt) | addyosmani/agent-skills (MIT, Copyright 2025 Addy Osmani) |
| `02-architecture-and-data` | `database-migrations` | [MIT](licenses/ecc-MIT.txt) | affaan-m/ECC (MIT, Copyright 2026 Affaan Mustafa) |
| `02-architecture-and-data` | `deprecation-and-migration` | [MIT](licenses/addyosmani-agent-skills-MIT.txt) | addyosmani/agent-skills (MIT, Copyright 2025 Addy Osmani) |
| `02-architecture-and-data` | `working-with-legacy-code` | [MIT](licenses/wondelai-skills-MIT.txt) | wondelai/skills (MIT, Copyright 2025 Wondel.ai sp. z o.o.) |
| `02-architecture-and-data` | `rust-go-design-patterns` | [Apache-2.0](LICENSE) | Original to this repository |
| `02-architecture-and-data` | `golang-design-patterns` | [MIT](licenses/samber-cc-skills-golang-MIT.txt) | samber/cc-skills-golang (MIT, Copyright 2026 Samuel Berthe) |
| `03-executors` | `migrate-to-rust` | [Apache-2.0](licenses/google-skills-Apache-2.0.txt) | google/skills migrate-to-rust (Apache-2.0, Copyright 2025 Google LLC) |
| `03-executors` | `rust-anything` | [MIT](licenses/rust-anything-MIT.txt) | erkamyaman/rust-anything (MIT, Copyright 2026 Erkam Yaman) |
| `03-executors` | `go-anything` | [MIT](licenses/go-anything-MIT.txt) | erwin-rs/go-anything (MIT, Copyright 2026 Anything Go contributors) |
| `03-executors` | `golang-modernize` | [MIT](licenses/samber-cc-skills-golang-MIT.txt) | samber/cc-skills-golang (MIT, Copyright 2026 Samuel Berthe) |
| `03-executors` | `go-modernize` | [MIT](licenses/go-agent-skills-MIT.txt) | eduardo-sl/go-agent-skills (MIT, Copyright 2026 Eduardo Spinelli de Lima) |
| `03-executors` | `go-test-quality` | [MIT](licenses/go-agent-skills-MIT.txt) | eduardo-sl/go-agent-skills (MIT, Copyright 2026 Eduardo Spinelli de Lima) |
| `03-executors` | `go-ci` | [MIT](licenses/go-agent-skills-MIT.txt) | eduardo-sl/go-agent-skills (MIT, Copyright 2026 Eduardo Spinelli de Lima) |
| `03-executors` | `ci-cd-and-automation` | [MIT](licenses/addyosmani-agent-skills-MIT.txt) | addyosmani/agent-skills (MIT, Copyright 2025 Addy Osmani) |
| `04-verification-and-security` | `blast-radius` | [MIT](licenses/pstack-MIT.txt) | cursor/plugins pstack (MIT, Copyright 2026 Lauren Tan) |
| `04-verification-and-security` | `parity-and-shadow-testing` | [Apache-2.0](LICENSE) | Original to this repository |
| `04-verification-and-security` | `contract-testing` | [MIT](licenses/petrkindlmann-qa-skills-MIT.txt) | petrkindlmann/qa-skills (MIT, Copyright 2026 Petr Kindlmann) |
| `04-verification-and-security` | `migration-security-review` | [Apache-2.0](LICENSE) | Original to this repository |
| `04-verification-and-security` | `security-audit` | [MIT](licenses/cloudflare-security-audit-MIT.txt) | cloudflare/security-audit-skill (MIT, Copyright 2025-2026 Cloudflare, Inc.) |
| `04-verification-and-security` | `security-threat-model` | [Apache-2.0](LICENSE) | openai/skills security-threat-model (Apache-2.0) |
| `04-verification-and-security` | `principle-prove-it-works` | [MIT](licenses/pstack-MIT.txt) | cursor/plugins pstack (MIT, Copyright 2026 Lauren Tan) |
| `04-verification-and-security` | `tdd` | [MIT](licenses/pstack-MIT.txt) | cursor/plugins pstack (MIT, Copyright 2026 Lauren Tan) |
| `04-verification-and-security` | `benchmark-checklist` | [MIT](licenses/pstack-MIT.txt) | cursor/plugins pstack (MIT, Copyright 2026 Lauren Tan) |
| `05-learning-and-principles` | `self-improving-agent` | [MIT](licenses/agent-playbook-MIT.txt) | zhaono1/agent-playbook (MIT, Copyright 2026 Agent Playbook Contributors) |
| `05-learning-and-principles` | `postmortem-writing` | [MIT](licenses/wshobson-agents-MIT.txt) | wshobson/agents (MIT, Copyright 2024 Seth Hobson) |
| `05-learning-and-principles` | `reflect` | [MIT](licenses/pstack-MIT.txt) | cursor/plugins pstack (MIT, Copyright 2026 Lauren Tan) |
| `05-learning-and-principles` | `correct` | [MIT](licenses/pstack-MIT.txt) | cursor/plugins pstack (MIT, Copyright 2026 Lauren Tan) |
| `05-learning-and-principles` | `principle-attack-the-premise` | [MIT](licenses/pstack-MIT.txt) | cursor/plugins pstack (MIT, Copyright 2026 Lauren Tan) |
| `05-learning-and-principles` | `principle-fix-root-causes` | [MIT](licenses/pstack-MIT.txt) | cursor/plugins pstack (MIT, Copyright 2026 Lauren Tan) |
| `05-learning-and-principles` | `principle-migrate-callers-then-delete-legacy-apis` | [MIT](licenses/pstack-MIT.txt) | cursor/plugins pstack (MIT, Copyright 2026 Lauren Tan) |
| `05-learning-and-principles` | `principle-sequence-verifiable-units` | [MIT](licenses/pstack-MIT.txt) | cursor/plugins pstack (MIT, Copyright 2026 Lauren Tan) |
| `05-learning-and-principles` | `principle-make-operations-idempotent` | [MIT](licenses/pstack-MIT.txt) | cursor/plugins pstack (MIT, Copyright 2026 Lauren Tan) |
| `06-post-migration` | `rust-framework-playbooks` | [Apache-2.0](LICENSE) | Original to this repository (concepts informed by permissive MIT/Apache-2.0 upstream skills: loco-rs/loco, nodnarbnitram/claude-code-extensions, Mindrally/skills, longbridge/gpui-kit, bobmatnyc/claude-mpm-skills, existential-birds/beagle, pedromneto97/custom-skills, TerminalSkills/skills, Nevaberry/nevaberry-plugins, full-stack-skills/rust-skills, gamedev-skills/awesome-gamedev-agent-skills, vanillagreencom/kendex, gregorycarnegie/egui-agent-skills; no files copied) |

## Included license files

- [`LICENSE`](LICENSE) (Apache License 2.0 — repository root license)
- [`licenses/addyosmani-agent-skills-MIT.txt`](licenses/addyosmani-agent-skills-MIT.txt)
- [`licenses/agent-playbook-MIT.txt`](licenses/agent-playbook-MIT.txt)
- [`licenses/cloudflare-security-audit-MIT.txt`](licenses/cloudflare-security-audit-MIT.txt)
- [`licenses/ecc-MIT.txt`](licenses/ecc-MIT.txt)
- [`licenses/go-agent-skills-MIT.txt`](licenses/go-agent-skills-MIT.txt)
- [`licenses/go-anything-MIT.txt`](licenses/go-anything-MIT.txt)
- [`licenses/google-skills-Apache-2.0.txt`](licenses/google-skills-Apache-2.0.txt)
- [`licenses/petrkindlmann-qa-skills-MIT.txt`](licenses/petrkindlmann-qa-skills-MIT.txt)
- [`licenses/pstack-MIT.txt`](licenses/pstack-MIT.txt)
- [`licenses/rust-anything-MIT.txt`](licenses/rust-anything-MIT.txt)
- [`licenses/samber-cc-skills-golang-MIT.txt`](licenses/samber-cc-skills-golang-MIT.txt)
- [`licenses/softaworks-agent-toolkit-MIT.txt`](licenses/softaworks-agent-toolkit-MIT.txt)
- [`licenses/wondelai-skills-MIT.txt`](licenses/wondelai-skills-MIT.txt)
- [`licenses/wshobson-agents-MIT.txt`](licenses/wshobson-agents-MIT.txt)
