# Infra vs Engineering Cost Model

Use this during Challenge (question 4) and again at go/no-go with
measured instance counts and RSS. A rewrite that does not pay back —
and has no other measured goal (latency, reliability, compliance) —
should not proceed on cost rhetoric alone.

All dollar figures in the worked examples below are **examples**, not
quotes or recommendations. Replace them with the team's invoice,
committed-use rates, and a fully loaded engineering rate.

## Formula

If the invoice already gives a monthly app-tier cost, use it:

```
monthly_infra = (amount on the invoice attributable to the service)
```

If you must build it from resources:

```
monthly_infra = instances × (
    ram_gb × usd_per_gb_ram_month
  + vcpu   × usd_per_vcpu_month
  + usd_per_instance_month
)
```

Then:

```
infra_delta_per_month     = monthly_infra_before − monthly_infra_after
net_monthly_savings       = infra_delta_per_month − ongoing_monthly_cost
engineering_cost          = hours × fully_loaded_hourly_rate
payback_months            = engineering_cost / net_monthly_savings
                            if net_monthly_savings > 0
                            else "does not pay back on infra"
```

`ongoing_monthly_cost` covers two-stack operations, extra on-call,
new observability bills, and compile/CI minutes that will not go
away during a hybrid — often under-counted. If the hybrid is
permanent, this term never drops to zero.

Also record non-money goals next to the spreadsheet: p95 the user
feels, error rate, compliance, density that unblocks a neighbor,
hiring. Money is not the only valid reason, but it must be named.

## Worked template

Copy and fill. Keep the units.

```markdown
## Cost model (replace example figures with invoice numbers)

| Item | Before | After | Notes |
| :--- | :----- | :---- | :---- |
| Instances |  |  | App tier only; exclude one-off bastions |
| RAM per instance (GB) |  |  | Measured RSS + headroom, not the marketing size only |
| vCPU per instance |  |  | |
| Unit prices |  |  | $ / GB-RAM-month, $ / vCPU-month, $ / instance-month |
| Monthly infra |  |  | From invoice or the formula |
| Ongoing extra ops / month | — |  | Two stacks, CI, on-call |
| Engineering hours | — |  | Calendar time through parity and canary, not "coding only" |
| Fully loaded hourly rate | — |  | |
| Engineering cost | — |  | hours × rate |
| Net monthly savings |  |  | infra_delta − ongoing |
| Payback months |  |  | or "does not pay back on infra" |
| Non-money goal |  |  | e.g. p95, error rate, compliance — or "none" |
```

The telemetry command `cost-estimate` prints this table. `--example`
fills the first worked example below, and labels every number as an
example.

## Worked example A — rewrite that does not pay back on infra

**All figures below are examples.**

A 4-instance Python API, 8 GB RAM and 2 vCPU each. Example unit
prices: $8 / GB-RAM-month, $15 / vCPU-month, $0 extra per instance.

- Before: `4 × (8×8 + 2×15) = 4 × 94 = $376 / month`
- After a rewrite sized to 2 instances of 2 GB / 2 vCPU:
  `2 × (2×8 + 2×15) = 2 × 46 = $92 / month`
- Infra delta: `$284 / month`
- Ongoing two-stack ops (example): `$40 / month`
- Net savings: `$244 / month`
- Engineering (example): 160 hours × $125/hour = `$20,000`
- Payback: `20000 / 244 ≈ 82 months` (almost seven years)

Challenge should reject a rewrite *justified only on infra* at this
payback, unless a non-money goal is real and measured. Buying a
slightly larger box, fixing queries, or dropping two of the four
workers after an optimize-in-place pass will usually win.

## Worked example B — density that can pay back

**All figures below are examples.**

A JVM service on 12 instances of 16 GB / 4 vCPU because RSS will not
fit denser. Same example unit prices as A.

- Before: `12 × (16×8 + 4×15) = 12 × 188 = $2,256 / month`
- After a measured sidecar + right-sized remainder, 4 instances of
  4 GB / 2 vCPU: `4 × (4×8 + 2×15) = 4 × 62 = $248 / month`
- Infra delta: `$2,008 / month`
- Ongoing extra ops (example): `$150 / month`
- Net savings: `$1,858 / month`
- Engineering (example): 400 hours × $125/hour = `$50,000`
- Payback: `50000 / 1858 ≈ 27 months`

This *can* be a cost argument, but only after Stage 0 measured the
RSS, after cheap JVM/GC/query work was tried
([stacks.md](stacks.md)), and after Challenge still sees a gap.
27 months is not automatic approval — opportunity cost and cutover
risk still need an owner.

## Rules of use

- Use the same hardware class and traffic shape as the benchmarks.
  A laptop RSS number is not an invoice.
- Do not count database, CDN, or warehouse savings a language change
  will not produce.
- Re-run the model at go/no-go with *measured* after-RSS and the
  actual instance shape you would buy, not the hoped-for shape.
- If `net_monthly_savings ≤ 0`, the verdict on cost grounds is
  `do_nothing` or `keep_optimize`, unless a named non-money goal
  carries the decision.
