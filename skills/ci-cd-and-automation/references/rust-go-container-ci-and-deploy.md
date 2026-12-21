# Rust / Go Container CI, Observability Gate & Deploy (Brownfield-First)

Use this reference after plan approval (Layer 03) to make every migrated Rust or Go service build, test and ship through **the delivery tooling the repository already has**, validated on the three Linux container baselines. It covers four things: detecting the existing infrastructure, the one-command three-container CI matrix, the observability/performance gate hook, and production deploy templates. **Templates never deploy on their own**; production rollout, DNS and traffic changes stay with the user.

## 0. Brownfield-first rule (mandatory before writing any CI, container or proxy config)

Do **not** assume a greenfield pipeline, a fresh Helm chart or a new Caddy proxy. First inspect and record, with full-path `[relative/path/file:line]` citations (read-only; this inventory belongs in Etapa 0 — Cartografía; see the infra/CI inventory step of the Etapa 0 — Cartografía contract in Layer 01 `modernize-backend`):

| Layer | What to look for | Typical markers |
| --- | --- | --- |
| Reverse proxy / ingress / edge | Nginx, Apache, HAProxy, Traefik, Envoy, Kubernetes Ingress, Gateway API | `nginx.conf`, `sites-available/`, `conf.d/*.conf`, `.htaccess`, `httpd.conf`, `haproxy.cfg`, `traefik*.{yml,toml}`, `envoy.yaml`, `kind: Ingress`, `kind: HTTPRoute`/`Gateway` |
| Orchestration / packaging | Kubernetes manifests, Helm charts, Kustomize, Docker Compose, systemd, existing Dockerfiles | `Chart.yaml`, `values*.yaml`, `templates/`, `kustomization.yaml`, `overlays/`, `docker-compose*.yml`, `compose.yaml`, `*.service`, `Dockerfile*`, `Containerfile` |
| CI/CD | GitHub Actions, GitLab CI, Jenkins, Azure Pipelines, Bitbucket Pipelines, CircleCI | `.github/workflows/*.yml`, `.gitlab-ci.yml`, `Jenkinsfile`, `azure-pipelines*.yml`, `bitbucket-pipelines.yml`, `.circleci/config.yml` |
| Existing WAF / bot protection / observability | ModSecurity/Coraza, CrowdSec, cloud WAF, Prometheus/OpenTelemetry collectors | `crs-setup.conf`, `coraza*`, `crowdsec`, collector configs |

**Rule — modify and extend in place.** Update the existing pipeline, Helm charts, Kubernetes manifests, Compose files, systemd units and Nginx/ingress configs instead of replacing the orchestration or forcing a new proxy or CI tool. Typical in-place changes:

- **Multi-stage Dockerfile:** builder on Debian 13+ (trixie) / Ubuntu 26.04+ LTS (glibc) or Alpine 3.25+ (musl), minimal runtime stage, non-root user, `HEALTHCHECK` or probes.
- **Health / readiness probes:** point liveness at `/healthz` and readiness at `/readyz` (readiness checks the DB/dependencies); keep the probe mechanism the platform already uses.
- **Resource requests/limits:** resize for the smaller Rust/Go footprint using the measured baseline (RSS, CPU), never guessed values.
- **Build/test stages:** add or update the container matrix across `debian:trixie`, `ubuntu:26.04` and `alpine:3.25` inside the existing CI system.
- **Rollout steps:** add canary/shadow routing in the existing proxy/ingress (e.g. Nginx `split_clients`, Ingress canary annotations, mesh weights) and the rollback path, rather than introducing a new gateway.
- **Frontend steps:** frontend install/check/build use **Vite+ (`vp`) + Bun** (`bun install --frozen-lockfile`, `vp check`, `vp build`, `vp test`).

**Greenfield / replacement option only.** Offer Caddy + Coraza WAF + CrowdSec (§4) and fresh CI templates (§2–§3) only when no existing proxy/orchestrator/pipeline exists, or when the user explicitly asks to migrate off Nginx/Apache/etc. Record that choice as an explicit user decision in the ADR; never switch proxies or CI systems silently.

## 1. Target containers

| Image | Libc | Use |
| --- | --- | --- |
| `debian:trixie` (Debian 13+) | glibc | Default for glibc services and `.deb` packages |
| `ubuntu:26.04` (Ubuntu 26.04+ LTS) | glibc | Ubuntu LTS hosts, `.deb` packages |
| `alpine:3.25` (Alpine 3.25+) | musl | Small musl images and musl binaries only |

Musl / Alpine caveats (unchanged from v5):
- Alpine binaries do not run on glibc hosts; glibc `.deb` / `.rpm` / AppImage artifacts stay on Debian 13+ / Ubuntu 26.04+ LTS.
- Tauri v2 on Alpine: Alpine 3.25+ ships `webkit2gtk-4.1-dev`; install `font-dejavu` because Alpine containers ship no fonts.
- Rust on musl defaults to static linking: use `-C target-feature=-crt-static` or install `*-static` packages, which not every dependency provides.
- The Bun installer needs `unzip` on minimal images. RHEL 9 / Rocky 9 cannot build Tauri v2 natively (no `webkit2gtk4.1-devel`).

## 2. One-command local runner

`scripts/ci-matrix.sh` — `make ci` runs the same script. It builds and tests inside all three containers and fails on the first error.

```bash
#!/usr/bin/env bash
# scripts/ci-matrix.sh — build + test on debian:trixie, ubuntu:26.04, alpine:3.25
set -euo pipefail
ENGINE="${CONTAINER_ENGINE:-docker}"
IMAGES=("${DEBIAN_IMAGE:-debian:trixie}" "${UBUNTU_IMAGE:-ubuntu:26.04}" "${ALPINE_IMAGE:-alpine:3.25}")
ROOT="$(pwd)"

read -r -d '' STEPS <<'EOF' || true
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
if command -v apt-get >/dev/null; then
  apt-get update -qq && apt-get install -y -qq --no-install-recommends curl ca-certificates unzip build-essential pkg-config git >/dev/null
else
  apk add --no-cache curl bash ca-certificates unzip build-base pkgconf git musl-dev >/dev/null
fi
curl -fsSL https://sh.rustup.rs | sh -s -- -y --profile minimal -c rustfmt -c clippy >/dev/null
. "$HOME/.cargo/env"
curl -fsSL https://bun.sh/install | bash >/dev/null
export PATH="$HOME/.bun/bin:$PATH"
bun add -g vite-plus >/dev/null   # provides the 'vp' CLI

# Frontend (Vite+ + Bun) — runs only when a package.json exists at the root or in ui/
for d in . ui; do
  if [ -f "$d/package.json" ]; then
    ( cd "$d" && bun install --frozen-lockfile && vp check && vp build )
  fi
done

# Rust
if [ -f Cargo.toml ]; then
  cargo fmt --all --check
  cargo clippy --workspace --all-targets -- -D warnings
  cargo test --workspace
  cargo build --workspace --release
fi
# Go
if [ -f go.mod ]; then
  test -z "$(gofmt -l .)"
  go vet ./...
  go test -race ./...
  go build ./...
fi

# Package / binary verification
if [ -d target/release ]; then find target/release -maxdepth 1 -type f -perm -u+x -exec file {} \; ; fi
EOF

for img in "${IMAGES[@]}"; do
  echo "==> $img"
  "$ENGINE" run --rm -v "$ROOT":/work -w /work "$img" bash -c "$STEPS" \
    || "$ENGINE" run --rm -v "$ROOT":/work -w /work "$img" sh -c "apk add --no-cache bash >/dev/null; bash -c \"$0\"" "$STEPS"
done
echo "ci-matrix: all containers passed"
```

```makefile
# Makefile
.PHONY: ci
ci:
	bash scripts/ci-matrix.sh
```

Notes:
- Pin toolchain versions (Rust toolchain file, Bun version, `vp` version) to match the repository's lockfiles; cache `~/.cargo/registry` and `~/.bun/install/cache` with named volumes for speed.
- If the repository already has a CI entry script or Makefile target, extend that script with the matrix instead of adding a second one.
- Report each container's commands, exit codes and results before human review; a missing or failing container is a failed gate.

## 3. CI matrix templates (greenfield, or to merge into the existing pipeline)

### GitHub Actions

```yaml
# .github/workflows/ci-matrix.yml  (new repo only; otherwise add this job to the existing workflow)
name: ci-matrix
on: [pull_request, push]
jobs:
  containers:
    strategy:
      fail-fast: false
      matrix:
        image: [debian:trixie, ubuntu:26.04, alpine:3.25]
    runs-on: ubuntu-latest
    container: ${{ matrix.image }}
    steps:
      - uses: actions/checkout@v6
      - name: Toolchains
        run: |
          if command -v apt-get; then apt-get update && apt-get install -y curl unzip build-essential pkg-config git ca-certificates;
          else apk add --no-cache curl bash unzip build-base pkgconf git musl-dev ca-certificates; fi
          curl -fsSL https://sh.rustup.rs | sh -s -- -y --profile minimal -c rustfmt -c clippy
          curl -fsSL https://bun.sh/install | bash
      - name: Frontend (Vite+ + Bun)
        run: |
          export PATH="$HOME/.cargo/bin:$HOME/.bun/bin:$PATH"
          bun add -g vite-plus
          bun install --frozen-lockfile && vp check && vp build
      - name: Rust
        run: |
          export PATH="$HOME/.cargo/bin:$PATH"
          cargo fmt --all --check
          cargo clippy --workspace --all-targets -- -D warnings
          cargo test --workspace
          cargo build --workspace --release
      - name: Binary verification
        run: file target/release/* || true
```

### GitLab CI

```yaml
# .gitlab-ci.yml  (merge these jobs into the existing file when one exists)
stages: [test]
.rust-bun:
  stage: test
  before_script:
    - if command -v apt-get; then apt-get update && apt-get install -y curl unzip build-essential pkg-config git ca-certificates; else apk add --no-cache curl bash unzip build-base pkgconf git musl-dev ca-certificates; fi
    - curl -fsSL https://sh.rustup.rs | sh -s -- -y --profile minimal -c rustfmt -c clippy
    - curl -fsSL https://bun.sh/install | bash
    - export PATH="$HOME/.cargo/bin:$HOME/.bun/bin:$PATH"
    - bun add -g vite-plus
  script:
    - bun install --frozen-lockfile && vp check && vp build
    - cargo fmt --all --check
    - cargo clippy --workspace --all-targets -- -D warnings
    - cargo test --workspace
    - cargo build --workspace --release
test:debian: { extends: .rust-bun, image: debian:trixie }
test:ubuntu: { extends: .rust-bun, image: ubuntu:26.04 }
test:alpine: { extends: .rust-bun, image: alpine:3.25 }
```

For Jenkins, Azure Pipelines, Bitbucket Pipelines or CircleCI, apply the same three-image matrix with the same commands, inside the existing pipeline definition.

## 4. Deploy templates (greenfield / explicit replacement only)

See §0: when a proxy, chart or manifests already exist, update them in place instead.

### Multi-stage Dockerfile — glibc (Debian 13+ / Ubuntu 26.04+)

```dockerfile
# syntax=docker/dockerfile:1
FROM debian:trixie AS builder
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates unzip build-essential pkg-config git \
 && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL https://sh.rustup.rs | sh -s -- -y --profile minimal && curl -fsSL https://bun.sh/install | bash
ENV PATH="/root/.cargo/bin:/root/.bun/bin:$PATH"
WORKDIR /src
COPY . .
RUN if [ -f package.json ]; then bun install --frozen-lockfile && bun add -g vite-plus && vp build; fi
RUN cargo build --release --locked

FROM debian:trixie-slim AS runtime
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --system --uid 10001 --no-create-home app
COPY --from=builder /src/target/release/app /usr/local/bin/app
USER 10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --retries=3 CMD curl -fsS http://127.0.0.1:8080/healthz || exit 1
ENTRYPOINT ["/usr/local/bin/app"]
```

### Multi-stage Dockerfile — musl (Alpine 3.25+)

```dockerfile
FROM alpine:3.25 AS builder
RUN apk add --no-cache curl bash unzip build-base pkgconf git musl-dev ca-certificates
RUN curl -fsSL https://sh.rustup.rs | sh -s -- -y --profile minimal && curl -fsSL https://bun.sh/install | bash
ENV PATH="/root/.cargo/bin:/root/.bun/bin:$PATH"
WORKDIR /src
COPY . .
RUN cargo build --release --locked --target x86_64-unknown-linux-musl   # or aarch64-unknown-linux-musl

FROM alpine:3.25 AS runtime
RUN apk add --no-cache ca-certificates curl && adduser -S -u 10001 app
COPY --from=builder /src/target/x86_64-unknown-linux-musl/release/app /usr/local/bin/app
USER 10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --retries=3 CMD curl -fsS http://127.0.0.1:8080/healthz || exit 1
ENTRYPOINT ["/usr/local/bin/app"]
```

Runtime hardening: non-root user, read-only root filesystem where possible, drop capabilities, no secrets baked into layers (pass them at runtime), pinned base image digests in production.

### Edge: Caddy + Coraza WAF + CrowdSec

```caddyfile
{
    order coraza_waf first
    order crowdsec before coraza_waf
}
example.com {
    crowdsec
    coraza_waf {
        load_owasp_crs
        directives `
            Include @coraza.conf-recommended
            Include @crs-setup.conf.example
            Include @owasp_crs/*.conf
            SecRuleEngine On
        `
    }
    reverse_proxy app:8080
    header {
        Strict-Transport-Security "max-age=31536000; includeSubDomains"
        X-Content-Type-Options nosniff
        -Server
    }
}
```

- Requires a Caddy build with the Coraza (`coraza-caddy`) and CrowdSec bouncer modules (`xcaddy build --with github.com/corazawaf/coraza-caddy/v2 --with github.com/hslatman/caddy-crowdsec-bouncer/...`); verify current module paths before building.
- Start Coraza in detection mode (`SecRuleEngine DetectionOnly`) against real traffic, tune false positives, then switch to `On`.
- WAF standard for this suite: **Caddy + Coraza WAF + CrowdSec**. Keep an existing Nginx + ModSecurity/other WAF in place and harden it, unless the user asks to replace it.

## 4b. Helm charts

When Etapa 0 found a Helm chart, audit and edit it in place with the dedicated [Helm charts reference](helm-charts.md): `Chart.yaml`, `values*.yaml`, Deployment/Service/Ingress/HPA/ConfigMap/PDB templates, probes, resources, graceful shutdown, OTel env, canary/shadow routing, and the mandatory `helm lint` / `helm template` / `kubeconform` / `kubectl --dry-run=client` / `helm diff upgrade` gates.

## 5. Observability & performance gate hook

Before cutover, run the before/after performance and observability gate in Layer 04 [parity-and-shadow-testing](../../../04-verification-and-security/parity-and-shadow-testing/PLAYBOOK.md): OpenTelemetry traces/metrics and `oha` or `k6` p50/p95/p99 and error-rate comparison between old and new under the same load. Add that job to the existing pipeline where it runs load tests; otherwise attach the results to the go/no-go report.
