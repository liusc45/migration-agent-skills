# Layer 3 — Executors (LOCKED until Plan Approval)

Execute approved Rust, Go, and CI/CD migrations. NEVER open or run before the user approves the plan.

| Playbook | When to open |
| --- | --- |
| [migrate-to-rust](migrate-to-rust/PLAYBOOK.md) | Own staged Safe Rust conversions with custom boundaries such as C/C++ FFI outside the rust-anything workflow. |
| [rust-anything](rust-anything/PLAYBOOK.md) | Own supported recorded unit or app ports with bridge, replay, diff and gate. Choose one owner per approved wave. |
| [go-anything](go-anything/PLAYBOOK.md) | Own approved Go ports with capture, comparison and verification gates. |
| [go-modernize](go-modernize/PLAYBOOK.md) | Single Go 1.21-1.27 stdlib/language modernizer (post-port or approved Go-in-place upgrades only). |
| [go-test-quality](go-test-quality/PLAYBOOK.md) | Write high-signal Go table-driven, concurrency, integration, and benchmark tests. |
| [go-ci](go-ci/PLAYBOOK.md) | Go target CI pipelines (GitHub Actions, golangci-lint v2, -race, govulncheck). Use instead of ci-cd-and-automation for Go. |
| [ci-cd-and-automation](ci-cd-and-automation/PLAYBOOK.md) | Non-Go CI/CD migrations, feature-flag staged rollouts, and rollback automation (use go-ci for Go pipelines). Brownfield-first: detect existing proxy/ingress (Nginx, Apache, HAProxy, Traefik, Envoy, Kubernetes Ingress/Gateway API), orchestration (Kubernetes, Helm, Kustomize, Compose, systemd) and CI (GitHub Actions, GitLab CI, Jenkins, Azure, Bitbucket, CircleCI) and modify them in place; one-command three-container matrix (Debian 13+ trixie, Ubuntu 26.04+ LTS, Alpine 3.25+ musl); dedicated Helm chart audit/edit and validation gates; greenfield deploy templates with Caddy + Coraza WAF + CrowdSec. |
