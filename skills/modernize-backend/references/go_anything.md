# go-anything in the modernize-backend workflow

[`go-anything`](https://github.com/erwin-rs/go-anything) (MIT, CLI v0.3.0) ports or rewrites code in Go and checks behavior against the original by capturing and comparing evidence. The upstream workflow skill is bundled at [`go-anything/SKILL.md`](https://github.com/liusc45/migration-agent-skills/blob/main/skills/go-anything/SKILL.md).

**Gate:** Inside `migration-suite`, `migration-suite` is the sole 6-layer orchestrator (standalone: `modernize-backend` is the orchestrator); `go-anything` is an executor that runs only approved verdicts. Its instruction to "take the port through implementation, verification, and delivery" for a whole app applies only **after** the user validates the plan. Stage 0 (baseline), Stage Challenge and the Stage 1 blueprint must be done and **validated by the user** before writing Go or capturing candidate evidence for a port. Before validation, `go-anything inventory` (read-only) may feed Stage 0/1, within the Stage 0 confirmation gate for executing cloned code.

## Install

```bash
go install github.com/erwin-rs/go-anything/cmd/go-anything@v0.3.0   # pinned version
go-anything version
```

## Where each command fits

| Stage | Command | Purpose |
| :-- | :-- | :-- |
| Stage 0 / 1 | `go-anything inventory --root PROJECT` | List source languages and project markers; inspect entry points, dependency manifests, tests and deployment. |
| Stage 1 plan | `migration-app.json` (whole app) | Version 1 plan with `app`, ordered `units` (optional `depends_on`) and required `integration`; each entry has an `id` and a root-relative `manifest`. Planning artifact for the blueprint. |
| Stage 1 plan | `migration.json` (per unit) | Version 1 case manifest: `unit` and ordered `cases`, each with `baseline` and `candidate` `argv`. |
| **User validates the blueprint** | — | Stop here until the user approves the `rewrite_go` (or hybrid) verdict. |
| Stage 2 | `go-anything capture --root PROJECT --side baseline` | Record original behavior (each case runs twice). |
| Stage 2 | implement in Go, then `go-anything capture --root PROJECT --side candidate` | Record the Go candidate. |
| Verification | `go-anything compare --root PROJECT` | Compare validated evidence and report differences. |
| Verification | `go-anything gate --root PROJECT` | Exit 0 all cases match, 1 measured difference, 2 validation/execution error. |
| Whole app | `go-anything app capture --side baseline`, `app status`, `app gate`, `app verify` | Track every unit, check recorded evidence, refresh captures in a disposable environment. |
| HTTP servers | `go-anything probe-http -- <server-command>` | Record a local HTTP server response sequence as a driver. |

## Per-unit cycle (after approval)

```bash
go-anything capture --root PROJECT --side baseline
# implement the unit in Go, run its tests, build the candidate
go-anything capture --root PROJECT --side candidate
go-anything compare --root PROJECT
go-anything gate --root PROJECT
```

## Iteration bound

Apply the modernize-backend bound: on test or parity (`compare` / `gate`) failure, fix the root cause and re-run, at most **5** iterations (or 15 minutes per phase). Then record the remaining gap and report it instead of looping.

## Definition of done

`go-anything gate` exits 0 for every unit (and `app gate` for whole apps), the original test suite and Go tests pass (`gofmt`, `go vet`, `golangci-lint`; see the bundled `go-modernize`, `go-test-quality` and `go-ci` skills), side effects not covered by drivers are checked, and the Stage Go/No-Go re-challenge is done. For a standalone rewrite, verify the packaged Go artifact in a clean environment without the original runtime.

## Checkpoints

After the blueprint is approved, follow the approved checkpoint policy: by default ask the user for go-ahead between phases/waves and units, unless the user authorized running straight through. After porting, `go-modernize` may be applied only to Go code already ported and approved.

## Notes

- Evidence covers stdout/stderr bytes and exit status; record runtime versions and external configuration separately.
- Captures can contain sensitive output. Keep evidence local unless it is appropriate to share.
- Scope credentials and live services out of tests with local fixtures.
