# NOTICE

This repository bundles third-party agent skills. Each keeps its upstream license; copies are in [`licenses/`](licenses/).

## modernize-backend (Apache-2.0)

- Source: the `modernize-backend` skill, a derivative of Google's `migrate-to-rust` skill:
  <https://github.com/google/skills/tree/main/skills/developers/migrate-to-rust> (Apache License 2.0, Copyright 2025 Google LLC).
- Changes in this repository: integration of `rust-anything`, `go-anything`, `migrate-to-rust` and pstack; an explicit plan-validation gate and orchestrator/precedence rules; four-layer architecture; non-1:1 migration planning; and the new references `references/rust_anything.md`, `references/go_anything.md` and `references/paradigm_gap_planning.md`. See [`skills/modernize-backend/NOTICE`](skills/modernize-backend/NOTICE).
- License: Apache-2.0 ([`skills/modernize-backend/LICENSE`](skills/modernize-backend/LICENSE)).

## rust-anything (MIT)

- Upstream: <https://github.com/erkamyaman/rust-anything>, path `skills/rust-anything/`
- Copyright (c) 2026 Erkam Yaman (erkamyaman)
- License: MIT ([`licenses/rust-anything-MIT.txt`](licenses/rust-anything-MIT.txt))

## go-anything (MIT)

- Upstream: <https://github.com/erwin-rs/go-anything>, path `skills/go-anything/SKILL.md`
- Copyright (c) 2026 Anything Go contributors
- License: MIT ([`licenses/go-anything-MIT.txt`](licenses/go-anything-MIT.txt))

## golang-modernize (MIT)

- Upstream: <https://github.com/samber/cc-skills-golang>, path `skills/golang-modernize/`
- Copyright (c) 2026 Samuel Berthe
- License: MIT ([`licenses/samber-cc-skills-golang-MIT.txt`](licenses/samber-cc-skills-golang-MIT.txt))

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
