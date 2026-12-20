# Layer 3 — Executors (LOCKED until Plan Approval)

Execute approved Rust, Go, and CI/CD migrations. NEVER open or run before the user approves the plan.

| Playbook | When to open |
| --- | --- |
| [migrate-to-rust](migrate-to-rust/PLAYBOOK.md) | Execute Rust rewrites/extractions with telemetry, PyO3/FFI, clippy, and PGO/LTO optimization. |
| [rust-anything](rust-anything/PLAYBOOK.md) | Run structured Rust porting workflows (worth-it/analyze for planning; bridge/go ONLY after approval). |
| [go-anything](go-anything/PLAYBOOK.md) | Execute structured Go porting workflows (inventory for planning; implementation ONLY after approval). |
| [golang-modernize](golang-modernize/PLAYBOOK.md) | Upgrade legacy Go codebases to modern Go stdlib, generics, iterators, and idioms. |
| [go-modernize](go-modernize/PLAYBOOK.md) | Apply targeted Go code-quality and stdlib modernization passes. |
| [go-test-quality](go-test-quality/PLAYBOOK.md) | Write high-signal Go table-driven, concurrency, integration, and benchmark tests. |
| [go-ci](go-ci/PLAYBOOK.md) | Set up Go CI linting, race detector, vulnerability checks, and release pipelines. |
| [ci-cd-and-automation](ci-cd-and-automation/PLAYBOOK.md) | Build or migrate CI/CD workflows, staged rollouts, and deployment automation. |
