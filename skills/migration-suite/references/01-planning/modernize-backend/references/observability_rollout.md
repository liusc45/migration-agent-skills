# Observability and Rollout

A migration is not done when A/B fixtures pass. The new path must be
operable: you should see the same classes of failure you could see
before, and you should be able to undo traffic quickly. Use this
reference from Stage 2 through the go/no-go gate.

## Tracing and metrics parity

- [ ] The same RED (rate, errors, duration) or equivalent SLI set
      exists for every migrated route: RPS, error ratio, p50/p95/p99.
- [ ] USE (utilization, saturation, errors) or equivalent host metrics
      exist for CPU, RSS, and pools (DB, HTTP, queue).
- [ ] Trace context crosses the proxy and both stacks (W3C `traceparent`
      or the previous standard already in use). A request that starts
      in the old app and touches the new service is one trace.
- [ ] High-cardinality labels (raw user ids, unsanitized URLs) are not
      exploded into metric series. Bound attributes deliberately.
- [ ] Dashboards used on-call are updated *before* cutover, not after
      the first incident. Compare a side-by-side view of old vs new
      for each peeled route.

If the old system had almost no telemetry, do not use that as an excuse
to ship a blind rewrite. Add a minimal baseline in Stage 0 so later
comparisons are possible.

## Structured logs

- [ ] Logs are structured (JSON or an equivalent) with a stable request
      id, trace id, route, status, and latency.
- [ ] Secrets, tokens, passwords, and raw card or government-id data
      never appear in logs. Add redaction tests where feasible.
- [ ] Log levels in production are intentional; debug is not left on.
- [ ] During coexistence, both apps emit enough fields to join a
      single request that crossed the proxy.

## Shadow traffic

- [ ] For read-mostly routes, duplicate production requests to the new
      service, **do not serve its response**, and log diffs (status,
      body ignoring volatile fields, and side-effect checksums when
      you can compute them safely).
- [ ] Shadow traffic on writes is dangerous. Prefer fixtures, a
      cloned database, or an idempotent sandbox. If you shadow a
      write path, it must not charge, email, or mutate production.
- [ ] Record the first systematic divergence; bisect it; do not
      widen traffic until the diff rate is understood.

## Feature flags and canary

- [ ] A flag or proxy rule can send 0%, a canary share, or 100% of
      a route to the new service without a redeploy of both apps.
- [ ] Canary starts with internal or low-risk traffic, then a small
      percentage of production, then a step-up with a hold between
      steps.
- [ ] Flags default to the old path. A failed flag evaluation is
      fail-closed toward the last known-good route.
- [ ] Each step has an owner and a time window. Do not "leave the
      canary on overnight" without an error budget and a page.

## Error budget and rollback triggers

Write these numbers *before* the first canary, using the Stage 0
baseline and the product SLO. Examples of form (replace with the
service's real SLO):

- Error ratio on the canary exceeds the old route by more than an
  agreed delta (for example, +0.5 percentage points) over N minutes.
- p95 or p99 exceeds the SLO, or regresses more than an agreed
  percentage against the old route on the same traffic shape.
- Parity diffs in shadow traffic exceed an agreed rate.
- RSS or CPU on the new instances threatens neighbors or the box.
- Any payment double-charge, auth outage, or data-loss event — this
  is an immediate rollback, not a budget spend.

An **error budget** says how much of that SLO can be burned by the
migration itself. When the budget is spent, freeze feature work on
the new path, fix or roll back, and re-open Challenge. Do not keep
peeling routes while the canary is already red.

## Rollback

- [ ] Rollback is one proxy or flag change, rehearsed, and documented
      in the runbook used at go/no-go.
- [ ] The old app remains deployable and compatible with the schema
      (see [web_backend.md](web_backend.md) §10).
- [ ] On-call knows the trigger list and the exact command or ticket
      to revert traffic.
- [ ] After a rollback, capture traces, logs, and the last canary
      numbers in the telemetry (`log-go-nogo`) before retrying.

## Order of operations

1. Baseline dashboards and structured logs on the current system.
2. Equal dashboards on the new service, with shared trace context.
3. Shadow traffic on safe routes; close parity gaps.
4. Canary with numeric rollback triggers and an error budget.
5. Step up only while the budget is intact.
6. At go/no-go, either proceed, hold the hybrid, or roll back —
   using the same triggers, not a new gut feel.

## Before/after performance & observability gate

Before go/no-go, compare old and new under the same load with OpenTelemetry traces/metrics on the new service (`tracing-opentelemetry` + OTLP for Rust) and `oha` or `k6` p50/p95/p99 latency and error-rate measurements. The full gate, thresholds and evidence rules live in Layer 04 `parity-and-shadow-testing` (Performance & observability gate).
