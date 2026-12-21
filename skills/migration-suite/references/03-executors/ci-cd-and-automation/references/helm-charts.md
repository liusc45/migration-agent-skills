# Helm Charts for Migrated Rust / Go Services (Audit & Edit In Place)

Dedicated, editable Helm reference for migration work. Use it after plan approval (Layer 03) when Etapa 0 — Cartografía found an existing Helm chart (see the delivery-infrastructure inventory in the Cartografía contract, Layer 01 `modernize-backend`). **Edit the existing chart in place.** Do not replace Helm with another packaging tool, and do not introduce a new chart, ingress controller or proxy unless no chart exists or the user explicitly asks. Drafts are shown in the plan; chart files change only after approval. Nothing here deploys: `helm upgrade`/`install` against a cluster stays with the user.

## 1. Audit the existing chart (read-only first)

Record every file with full-path `[relative/path/file:line]` citations and note which values each environment overrides.

| File | What to audit | Typical migration change |
| --- | --- | --- |
| `Chart.yaml` | `apiVersion` (v2), chart `version`, `appVersion`, dependencies (subcharts for DB, Redis, ingress) | Bump chart `version`; set `appVersion` to the new service version |
| `values.yaml` | Image repo/tag, `resources`, probes, env, `securityContext`, service ports, ingress | New image, Rust/Go resource sizing, probe paths, OTel env |
| `values-<env>.yaml` | Per-environment overrides (dev/staging/prod), canary weights, replica counts | Keep environment overrides; add canary values per environment |
| `templates/deployment.yaml` | Container ports, probes, `securityContext`, lifecycle, env/envFrom, volumes, checksum annotations | Probes `/healthz`/`/readyz`, non-root, `preStop`, config checksum |
| `templates/service.yaml` | Ports, `targetPort`, named ports | Match the new service port (e.g. 8080) |
| `templates/ingress.yaml` | Ingress class, annotations, TLS, canary annotations | Canary/shadow routing annotations |
| `templates/hpa.yaml` | CPU/memory targets, min/max replicas | Retune thresholds for the new footprint |
| `templates/configmap.yaml` | Config keys, mounted files | New config keys; keep legacy keys during coexistence |
| `templates/pdb.yaml` | `minAvailable` / `maxUnavailable` | Keep disruption budget during rollout |
| `templates/_helpers.tpl` | Labels/selectors | Do not change selectors (immutable on Deployments) |

Audit checklist:
- [ ] Chart and values files inventoried; environment overrides mapped.
- [ ] Current image, ports, probes, resources and security context recorded with `[file:line]`.
- [ ] Existing ingress controller identified (Ingress-Nginx, Gateway API, Traefik, other) and its canary mechanism noted.
- [ ] Existing secrets handling identified (Secret, sealed-secrets, external-secrets); never commit secret values.
- [ ] Existing observability identified (Prometheus annotations, OpenTelemetry Operator injection, sidecars).

## 2. Editable templates for Rust / Go services

Adapt names, indentation and value keys to the existing chart's conventions; these are snippets to merge, not a chart to drop in.

### `values.yaml` (merge into the existing values)

```yaml
image:
  repository: registry.example.com/team/orders-api
  tag: ""            # set by CI to the immutable commit SHA or release tag
  pullPolicy: IfNotPresent

service:
  port: 8080

probes:
  startupPath: /healthz
  livenessPath: /healthz
  readinessPath: /readyz

# Sized from the measured Rust/Go baseline (RSS, CPU under representative load),
# not copied from the legacy JVM/PHP/Node values and not guessed.
resources:
  requests:
    cpu: 50m
    memory: 64Mi
  limits:
    cpu: 500m
    memory: 256Mi

terminationGracePeriodSeconds: 30
preStopSleepSeconds: 5

otel:
  enabled: true
  endpoint: http://otel-collector.observability.svc:4317
  serviceName: orders-api

canary:
  enabled: false
  weight: 10
```

### `templates/deployment.yaml` (container section)

```yaml
spec:
  template:
    metadata:
      annotations:
        checksum/config: {{ include (print $.Template.BasePath "/configmap.yaml") . | sha256sum }}
    spec:
      terminationGracePeriodSeconds: {{ .Values.terminationGracePeriodSeconds | default 30 }}
      securityContext:
        runAsNonRoot: true
        runAsUser: 10001
        runAsGroup: 10001
        fsGroup: 10001
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: {{ .Chart.Name }}
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag | default .Chart.AppVersion }}"
          ports:
            - name: http
              containerPort: {{ .Values.service.port }}
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop: ["ALL"]
          startupProbe:
            httpGet: { path: {{ .Values.probes.startupPath | default "/healthz" }}, port: http }
            periodSeconds: 2
            failureThreshold: 30
          livenessProbe:
            httpGet: { path: {{ .Values.probes.livenessPath | default "/healthz" }}, port: http }
            periodSeconds: 10
            timeoutSeconds: 2
          readinessProbe:
            httpGet: { path: {{ .Values.probes.readinessPath | default "/readyz" }}, port: http }
            periodSeconds: 5
            timeoutSeconds: 2
          lifecycle:
            preStop:
              exec:
                command: ["sh", "-c", "sleep {{ .Values.preStopSleepSeconds | default 5 }}"]
          resources:
            {{- toYaml .Values.resources | nindent 12 }}
          env:
            {{- if .Values.otel.enabled }}
            - name: OTEL_SERVICE_NAME
              value: {{ .Values.otel.serviceName | quote }}
            - name: OTEL_EXPORTER_OTLP_ENDPOINT
              value: {{ .Values.otel.endpoint | quote }}
            - name: OTEL_RESOURCE_ATTRIBUTES
              value: "service.version={{ .Values.image.tag | default .Chart.AppVersion }}"
            {{- end }}
```

Notes:
- **Resources:** Rust and Go services usually need much less memory and fewer CPU cores than the JVM, PHP-FPM or Node processes they replace, but set requests/limits from the measured baseline and load test, with headroom; too-low memory limits cause OOMKills.
- **Probes:** `/healthz` = process alive; `/readyz` = dependencies (DB, cache) reachable. Use `startupProbe` for slow warm-ups (migrations, caches) instead of long liveness delays.
- **Graceful shutdown:** the app must trap `SIGTERM`, stop accepting new connections, drain in-flight requests and exit before `terminationGracePeriodSeconds`. The `preStop` sleep gives endpoints/ingress time to stop routing to the pod. On minimal images without a shell (`scratch`, distroless), use `preStop.sleep` (Kubernetes 1.29+) or a small helper binary.
- **Non-root:** a read-only root filesystem needs writable `emptyDir` mounts for any temp/cache paths.

### `templates/service.yaml`

```yaml
apiVersion: v1
kind: Service
metadata:
  name: {{ include "app.fullname" . }}
spec:
  selector:
    {{- include "app.selectorLabels" . | nindent 4 }}
  ports:
    - name: http
      port: {{ .Values.service.port }}
      targetPort: http
```

### Canary / shadow routing

**Ingress-Nginx** — a second release (or second Deployment/Service) named `<app>-canary` with canary annotations:

```yaml
# templates/ingress-canary.yaml (only when .Values.canary.enabled)
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: {{ include "app.fullname" . }}-canary
  annotations:
    nginx.ingress.kubernetes.io/canary: "true"
    nginx.ingress.kubernetes.io/canary-weight: {{ .Values.canary.weight | quote }}
    # Header-based canary (optional): route requests carrying the header to the new version
    # nginx.ingress.kubernetes.io/canary-by-header: "X-Canary"
spec:
  ingressClassName: nginx
  rules:
    - host: {{ .Values.ingress.host }}
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: {{ include "app.fullname" . }}-canary
                port:
                  number: {{ .Values.service.port }}
```

**Gateway API** — weighted backends on an existing `HTTPRoute`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: {{ include "app.fullname" . }}
spec:
  rules:
    - backendRefs:
        - name: {{ include "app.fullname" . }}-stable
          port: {{ .Values.service.port }}
          weight: {{ sub 100 .Values.canary.weight }}
        - name: {{ include "app.fullname" . }}-canary
          port: {{ .Values.service.port }}
          weight: {{ .Values.canary.weight }}
```

Shadow/mirroring: if the existing mesh or ingress supports mirroring (e.g. Gateway API `RequestMirror` filter where implemented, or mesh mirror policies), mirror read-only traffic to the new service with side effects disabled, following the shadow safety rules in Layer 04 `parity-and-shadow-testing`. Keep the existing ingress controller; do not swap it for another proxy.

### HPA and PDB

```yaml
# templates/hpa.yaml — retune targets after measuring the new service
spec:
  minReplicas: {{ .Values.autoscaling.minReplicas | default 2 }}
  maxReplicas: {{ .Values.autoscaling.maxReplicas | default 10 }}
  metrics:
    - type: Resource
      resource:
        name: cpu
        target: { type: Utilization, averageUtilization: {{ .Values.autoscaling.targetCPU | default 70 }} }
```

## 3. Mandatory Helm validation gates (before merge / deploy)

Run all gates and report commands, exit codes and output. A missing or failing gate blocks merge.

```bash
helm lint ./chart -f ./chart/values.yaml
helm lint ./chart -f ./chart/values-staging.yaml
helm template <release> ./chart -f ./chart/values-<env>.yaml > /tmp/rendered-<env>.yaml   # inspect rendered YAML
kubeconform -strict -summary /tmp/rendered-<env>.yaml
kubectl apply --dry-run=client -f /tmp/rendered-<env>.yaml     # schema/structure check without cluster writes
helm diff upgrade <release> ./chart -f ./chart/values-<env>.yaml   # only when cluster access exists (helm-diff plugin)
```

Inspection of rendered YAML:
- [ ] Probes point at `/healthz` / `/readyz` on the right port.
- [ ] `securityContext` is non-root, no privilege escalation, capabilities dropped.
- [ ] Requests/limits match the measured sizing; HPA targets consistent with requests.
- [ ] `terminationGracePeriodSeconds` and `preStop` present; app handles `SIGTERM`.
- [ ] OTel env vars present when telemetry is enabled; no secret values rendered in plain text.
- [ ] Selectors/labels unchanged; canary resources only rendered when enabled.
- [ ] `helm diff` shows only the intended changes.

If `kubeconform`, the `helm-diff` plugin or cluster access is unavailable, say so, run the available gates, and record the skipped gate as `skipped` with the reason in the JSONL stage log.
