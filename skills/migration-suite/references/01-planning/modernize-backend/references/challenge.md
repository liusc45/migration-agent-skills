# Challenge Protocol (Devil's Advocate)

Complete this stage after the Stage 0 baseline and **before** recommending or
implementing a rewrite, a hybrid, or a large optimize-in-place program. Revisit
it at the go/no-go gate with the new measurements. Log answers with
`scripts/telemetry.py log-challenge` and the final gate with `log-go-nogo`.

The job is not to defend a language. The job is to find the cheapest safe way
to fix a measured problem — including doing nothing.

## Evidence rule

Every answer must cite at least one of:

- A number from this run (RSS, RPS, p50/p95/p99, CPU, query time, row counts)
- A production artifact (slow-query log, APM, invoice, SLO, incident)
- `unknown — measure X` followed by actually measuring X before deciding

A generic claim ("Rust is faster", "Django cannot scale", "we should modernize")
is not evidence.

## Questions (all required)

### 1. Is a migration needed at all?

- What problem is being solved: cloud bill, tail latency, reliability, team
  preference, compliance, or a desire to learn a new stack?
- Who feels the pain today, and how often?
- If the only driver is preference, say so. Preference can be a reason, but it
  is not a performance reason.

### 2. What is the real bottleneck?

Rank these with evidence; do not assume it is "the language":

- Application CPU / GC / GIL
- Database queries, missing indexes, N+1, locks, or missing `select_related`
- Connection pool exhaustion
- Caching (absent, stampeded, or wrong TTL)
- Infrastructure (undersized machine, noisy neighbor, disk, network RTT)
- Architecture (chatty RPCs, synchronous fan-out, a single monolith hot path)
- A slow third-party API you cannot rewrite

A language change will not fix a missing index or a chatty schema. If the
database accounts for most of p95, treat a rewrite as unlikely to pay off until
the queries are fixed and the baseline is re-measured.

### 3. What happens if we do nothing?

Describe 6–12 months of inaction: headroom to the next capacity wall, cost
trend, operational risk, and whether a cheaper mitigation (more RAM, a replica,
a cache) absorbs the growth. If "do nothing" is acceptable, that is a valid
verdict.

### 4. Is the benefit worth the cost?

Include all of: engineering calendar time, review and QA, team learning curve,
hiring and on-call, opportunity cost (features not shipped), and cutover risk
(data, auth, payments). Compare that cost to the measured benefit (for example,
dollars of hardware, or milliseconds of p95 that users actually feel).

### 5. Are the benchmarks representative?

Challenge the Stage 0 numbers themselves:

- Was the load peak-like, or a warm cache on a tiny fixture?
- Were payloads, auth, and row counts in the production range?
- Was the database on the same class of hardware and with realistic indexes?
- Are we measuring the endpoint that matters, or `/health`?

If the benchmark is not representative, do not use it to justify a verdict.
Fix the benchmark first.

### 6. What are the hidden costs?

Call out at least: library and ecosystem gaps (admin panels, AI/ML, reporting,
PDF/excel, payments), hiring and retention, compile and CI times, slower
prototyping, operational unfamiliarity, and the cost of maintaining two stacks
during a hybrid period.

AI/ML, notebooks, and most computer-vision / LLM tooling should be assumed to
stay in Python unless there is a measured, bounded kernel that is worth
extracting.

### 7. Is there a cheaper fix?

Before a rewrite, explicitly consider and, where cheap, try:

- Indexes, `EXPLAIN ANALYZE`, fixing N+1, better aggregation
- Caching (application, query, HTTP, CDN)
- gunicorn / uvicorn / worker / thread / pool tuning
- PyPy or a newer CPython, where compatible
- A read replica or connection pooler
- Extracting one hot function with PyO3/maturin and leaving the app in Python
- Buying a larger machine for less than the rewrite would cost

Document which of these were tried, and the before/after numbers.

### 8. Challenge the premise and this skill's own biases

Write down:

- The user's premise, and a reason it might be wrong
- The assumption *you* are most likely over-weighting (for example, "Rust will
  cut RAM a lot" when p95 is database-bound; or "keep Python" when measured
  RSS is the bill and a small Axum service would shrink the footprint)

If this skill seems to be steering toward Rust out of habit, stop and say so.

### 9. Counter-arguments for every candidate verdict

For each option still on the table, write the **strongest** case against it:

| Verdict | Challenge it by asking… |
| :------ | :---------------------- |
| Do nothing | Are we walking into a capacity or reliability wall we can already see? |
| Keep and optimize | Have we already taken the easy wins? Is the remaining gap structural? |
| Rewrite in Axum | Are we underestimating auth, jobs, admin, and everything around the hot path? |
| Rewrite in Loco + SeaORM | Is this a Rails-shaped rewrite of a system that only needed a smaller service? |
| Hybrid strangler-fig | Can the team operate two stacks long enough, and is the proxy/routing sound? |
| PyO3 / maturin | Is FFI and packaging complexity higher than a small standalone service? |
| Rewrite in Go | Are we choosing familiarity at the expense of a better-measured option, or vice versa? |

A verdict without a counter-argument is not ready.

### 10. Falsifiable hypothesis

State the working hypothesis in one paragraph, then one measurement that would
change your mind (for example: "If adding the missing index and Redis cache
drops p95 below the SLO on production-like load, we will not rewrite").

## Output format

Produce a short markdown write-up with: answers to 1–10, a component-level
leaning (not yet a final order to implement), and a clear **stop / measure
more / proceed to the blueprint** recommendation. Present it to the user
before Stage 1 recommendations are treated as approved.

## Go/no-go (after parity and benchmarks)

Re-open this document. Update answers 4, 5, 7, and 9 with the new RSS, RPS,
percentile, and parity results. Then choose exactly one:

- **Stop** — measured gain does not justify further work
- **Roll back** — parity, correctness, or operations failed the bar
- **Hold the hybrid** — keep the peeled routes, do not enlarge the rewrite
- **Proceed** — numbers support the next slice, with written rollback criteria

If the results surprise you (optimize-in-place already won; the Rust port
regressed p95; parity will not close), change the verdict. That is success
for this stage, not a failure of the skill.
