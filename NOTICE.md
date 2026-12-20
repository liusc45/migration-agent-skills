# NOTICE

This repository bundles third-party agent skills. Each keeps its upstream license; copies are in [`licenses/`](licenses/).

## modernize-backend (Apache-2.0)

- Source: the `modernize-backend` skill, a derivative of Google's `migrate-to-rust` skill:
  <https://github.com/google/skills/tree/main/skills/developers/migrate-to-rust> (Apache License 2.0, Copyright 2025 Google LLC).
- Changes in this repository: integration of `rust-anything`, `go-anything`, `migrate-to-rust` and pstack; an explicit plan-validation gate and orchestrator/precedence rules; four-layer architecture; non-1:1 migration planning; and the new references `references/rust_anything.md`, `references/go_anything.md` and `references/paradigm_gap_planning.md`. See [`skills/modernize-backend/NOTICE`](skills/modernize-backend/NOTICE).
- License: Apache-2.0 ([`skills/modernize-backend/LICENSE`](skills/modernize-backend/LICENSE)).

## PHP -> Rust playbook: adapted concepts (no copied files)

- `skills/modernize-backend/references/php_to_rust_migration.md` adapts ideas, rewritten in original wording, from:
  - <https://github.com/AsyrafHussin/agent-skills>, skill `laravel-php-to-rust` (MIT, Copyright (c) 2026 Asyraf Hussin): Laravel PHP -> Laravel for Rust concept mappings, missing-feature gaps, and beta-API caution. No files were copied.
  - <https://github.com/erikwang2013/coding-to-rust>, skill `php-to-rust` (no license published): general ideas only (request-scoped vs long-lived runtime, incremental migration order). No text was copied.
  - <https://github.com/anthropics/code-migration-kit-with-claude-code> (Apache License 2.0, Copyright 2026 Anthropic, PBC): high-level process ideas only (public-surface parity judge, frozen rulebook during loops, separate adversarial reviewers), summarized in `skills/modernize-backend/SKILL.md`. No text was copied.

## codeigniter-to-rust (MIT frontmatter; repository content under Apache-2.0)

- `skills/codeigniter-to-rust/` is original documentation written for this repository. Its CI3/CI4 structure (strict version separation, version markers, topic coverage such as HMVC, hooks, filters, entities, Shield and Spark commands) was informed by <https://github.com/yasserstudio/codeigniter-skills> (MIT, Copyright (c) 2026 yasserstudio). No files or text from that project were copied.

## spring-boot-to-rust (MIT frontmatter; repository content under Apache-2.0)

- `skills/spring-boot-to-rust/` is original documentation written for this repository. Ideas were adapted and rewritten in original wording from:
  - <https://github.com/ressKim-io/ress-claude-agents>, skill `rust-from-spring` (MIT, Copyright (c) 2026 ressKim-io): Spring -> Rust idiomatic mappings such as DI -> explicit construction in `main`/`AppState`, `@Transactional` -> `pool.begin()`, `@ControllerAdvice` -> `IntoResponse`, `@Valid` -> newtypes, Flyway -> `sqlx::migrate!`. No files or text were copied.
  - <https://github.com/rewrite-rs/skills>, skill `port-from-java` (BSD 3-Clause, Copyright (c) 2026-Present, rewrite.rs): Java parity traps (silent integer wraparound, UTF-16 strings, null, `equals`/`hashCode`) and differential verification over a corpus with one case per trap. No files or text were copied.
  - <https://github.com/full-stack-skills/rust-skills>, skill `rust-java-migration` (Apache License 2.0): parity-first process, inventories before implementation, and not translating frameworks literally. No files or text were copied.
  - <https://github.com/FaridMahmudlu/port-to-rust> (MIT, Copyright (c) 2026 Farid Mahmudlu): test-first workflow that captures behavior before translating, and Java semantic pitfalls. No files or text were copied.
  - <https://github.com/erikwang2013/coding-to-rust>, skill `java-to-rust` (no license published), and <https://github.com/ricky8221/seatlock-rust-migration> (no license published): conceptual reference only (mapping tables topics, service-by-service migration, measured RAM comparison). No text was copied.

## rust-anything (MIT)

- Upstream: <https://github.com/erkamyaman/rust-anything>, path `skills/rust-anything/`
- Copyright (c) 2026 Erkam Yaman (erkamyaman)
- License: MIT ([`licenses/rust-anything-MIT.txt`](licenses/rust-anything-MIT.txt))

## go-anything (MIT)

- Upstream: <https://github.com/erwin-rs/go-anything>, path `skills/go-anything/SKILL.md`
- Copyright (c) 2026 Anything Go contributors
- License: MIT ([`licenses/go-anything-MIT.txt`](licenses/go-anything-MIT.txt))

## go-modernize, go-test-quality, go-ci (MIT)

- Upstream: <https://github.com/eduardo-sl/go-agent-skills>, paths `skills/(code-quality)/go-modernize/`, `skills/(testing)/go-test-quality/`, `skills/(workflow)/go-ci/`
- Copyright (c) 2026 Eduardo Spinelli de Lima
- License: MIT ([`licenses/go-agent-skills-MIT.txt`](licenses/go-agent-skills-MIT.txt))

## pstack (MIT)

- Upstream: <https://github.com/cursor/plugins/tree/main/pstack> (commit `37a77f767cd0a409a746e00bff005f6a9166d218`), by Lauren Tan (poteto)
- Included: all 60 skills from `pstack/skills/` (placed under `skills/`), plus `pstack/docs/` → `docs/`, `pstack/agents/` → `agents/`, `pstack/automations/` → `automations/`
- Copyright (c) 2026 Lauren Tan
- License: MIT ([`licenses/pstack-MIT.txt`](licenses/pstack-MIT.txt))
- Change: in `skills/poteto-help/SKILL.md`, the relative link `../../README.md` was changed to <https://github.com/cursor/plugins/blob/main/pstack/README.md>.

## migrate-to-rust (Apache-2.0)

- Upstream: <https://github.com/google/skills/tree/main/skills/developers/migrate-to-rust> (google/skills commit `4f45609398939b38c39045e4c1d0a184b99838ac`), copied unchanged into `skills/migrate-to-rust/`
- Copyright 2025 Google LLC
- License: Apache License 2.0 ([`licenses/google-skills-Apache-2.0.txt`](licenses/google-skills-Apache-2.0.txt), same terms as the root `LICENSE`)

## paradigm-migration-planner (Apache-2.0)

- Original skill written for this repository (no upstream).
- License: Apache License 2.0 (root LICENSE; a copy is included in `skills/paradigm-migration-planner/LICENSE`).

## database-migrations (MIT)

- Upstream: <https://github.com/affaan-m/ECC>, path `skills/database-migrations/` (commit `794513ac4b188d2bca645a9e44e258c89c8ba92e`), copied unchanged
- Copyright (c) 2026 Affaan Mustafa
- License: MIT ([`licenses/ecc-MIT.txt`](licenses/ecc-MIT.txt))

## deprecation-and-migration, ci-cd-and-automation (MIT)

- Upstream: <https://github.com/addyosmani/agent-skills>, path `skills/<name>/` (commit `6d9652ef3c1d10676d2bd61284e66c86cd3c6b41`), copied unchanged
- Copyright (c) 2025 Addy Osmani
- License: MIT ([`licenses/addyosmani-agent-skills-MIT.txt`](licenses/addyosmani-agent-skills-MIT.txt))

## working-with-legacy-code (MIT)

- Upstream: <https://github.com/wondelai/skills>, path `working-with-legacy-code/` (commit `a060189f9381540537d899f44761ed08e5e7fa53`), copied unchanged
- Copyright (c) 2025 Wondel.ai sp. z o.o.
- License: MIT ([`licenses/wondelai-skills-MIT.txt`](licenses/wondelai-skills-MIT.txt))

## contract-testing (MIT)

- Upstream: <https://github.com/petrkindlmann/qa-skills>, path `skills/contract-testing/` (commit `5087a3461d49da76b1e794d9b0bfbd23f38dc75b`), copied unchanged
- Copyright (c) 2026 Petr Kindlmann
- License: MIT ([`licenses/petrkindlmann-qa-skills-MIT.txt`](licenses/petrkindlmann-qa-skills-MIT.txt))

## security-audit (MIT)

- Upstream: <https://github.com/cloudflare/security-audit-skill>, path `skills/security-audit/` (commit `ff8913ca900023b4b50b7d0db54fb9c321d7d29f`), copied unchanged
- Copyright (c) 2025-2026 Cloudflare, Inc.
- License: MIT ([`licenses/cloudflare-security-audit-MIT.txt`](licenses/cloudflare-security-audit-MIT.txt))

## postmortem-writing (MIT)

- Upstream: <https://github.com/wshobson/agents>, path `plugins/incident-response/skills/postmortem-writing/` (commit `ec7a90c03fcb6a453bf79e14de611b23d04c1c53`), copied unchanged
- Copyright (c) 2024 Seth Hobson
- License: MIT ([`licenses/wshobson-agents-MIT.txt`](licenses/wshobson-agents-MIT.txt))

## rust-go-design-patterns, system-icd-and-rfc, parity-and-shadow-testing, migration-security-review (Apache-2.0)

- Original skills written for this repository (no upstream).
- License: Apache License 2.0 (root LICENSE; a copy is included in each skill folder).

## rust-framework-playbooks (Apache-2.0)

- Original curated skill written for this repository (no upstream files copied verbatim).
- Technical patterns and version pitfalls informed by permissive open-source upstream skills audited for MIT / Apache-2.0 compatibility:
  - `loco-rs/loco` (Apache-2.0), `longbridge/gpui-kit` (Apache-2.0), `Mindrally/skills` (Apache-2.0), `existential-birds/beagle` (Apache-2.0), `TerminalSkills/skills` (Apache-2.0), `full-stack-skills/rust-skills` (Apache-2.0), `gamedev-skills/awesome-gamedev-agent-skills` (Apache-2.0)
  - `nodnarbnitram/claude-code-extensions` (MIT), `bobmatnyc/claude-mpm-skills` (MIT), `pedromneto97/custom-skills` (MIT), `Nevaberry/nevaberry-plugins` (MIT), `vanillagreencom/kendex` (MIT), `gregorycarnegie/egui-agent-skills` (MIT)
- Unlicensed upstream repos (`salvo-rs/salvo-skills`, `lassejlv/skills`, `Daiki48/dotfiles`, `blacktop/dotfiles`, `avbel/ai-skills`) were excluded from copying.
- License: Apache License 2.0 (root `LICENSE`; a copy is included in `skills/rust-framework-playbooks/LICENSE`).

## Pruned skills (ideas paraphrased, no text copied)

Short heuristics from the removed skills `golang-design-patterns` and `golang-modernize` (MIT, Samuel Berthe, <https://github.com/samber/cc-skills-golang>), `self-improving-agent` (MIT, Agent Playbook Contributors, <https://github.com/zhaono1/agent-playbook>), `security-threat-model` (Apache-2.0, OpenAI, <https://github.com/openai/skills>), plus `sharpen`, `reflect` and `principle-migrate-callers-then-delete-legacy-apis` (pstack, see above), were rewritten in our own words into `rust-go-design-patterns`, `go-modernize`, `correct`, `migration-security-review`, `paradigm-migration-planner` and `deprecation-and-migration`. Likewise, ideas from `hexagonal-architecture` (MIT, ECC, Affaan Mustafa), `api-and-interface-design` (MIT, Addy Osmani) and from the pstack skills `how`, `why`, `architect`, `blast-radius`, `interrogate`, `tdd` and the `principle-*` skills `prove-it-works`, `attack-the-premise`, `fix-root-causes`, `sequence-verifiable-units` and `make-operations-idempotent`, plus the unchanged third-party skills `c4-architecture` and `documentation-and-adrs` (no longer vendored), were rewritten in our own words into `rust-go-design-patterns`, `system-icd-and-rfc`, `parity-and-shadow-testing`, `modernize-backend` (including its `references/cartografia.md`), `paradigm-migration-planner` and `rust-framework-playbooks`. These skills were removed from the bundled suite; the pstack folders remain in the repository as standalone skills, and the other removed skills stay installable from their upstream repositories. Licenses: [`licenses/samber-cc-skills-golang-MIT.txt`](licenses/samber-cc-skills-golang-MIT.txt), [`licenses/agent-playbook-MIT.txt`](licenses/agent-playbook-MIT.txt).
