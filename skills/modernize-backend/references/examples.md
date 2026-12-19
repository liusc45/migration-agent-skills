# Worked Examples (Short)

These are illustrative walk-throughs, not mandates. Numbers are
**examples**. In a real run, replace them with Stage 0 measurements
and a complete Challenge write-up. The point is the shape of the
argument: evidence → cheaper-fix attempt → verdict → counter-argument.

## 1. Django CRUD app — verdict: `keep_optimize`

**Context.** A mid-size Django + DRF app: CRUD over customers, orders,
and a staff admin. The team asked to "move it to Rust because Django
is slow and heavy."

**Stage 0 (example numbers).** On production-like payloads, 4 gunicorn
workers, Postgres on the same class of hardware as production:

- Idle RSS ≈ 650 MB; under load ≈ 850 MB
- 3,100 RPS is *not* the issue — the endpoint that matters does 40 RPS
  at peak, p95 = 280 ms, p99 = 900 ms
- `EXPLAIN` and a request log show an N+1 on order-line fetches and a
  missing index on `orders.customer_id`

**Challenge (abridged).** The pain is tail latency on one list
endpoint, not RAM and not language. Doing nothing leaves a visible
SLO miss. A Loco rewrite would also have to replace admin, auth
hashes, and Celery. The cheaper fix (indexes + `select_related` /
`prefetch_related` + a modest cache) has not been tried. Assumption
at risk: "Rust is always leaner" — here the database dominates p95.

**Cheaper fix (example result).** After the index and prefetch, p95
= 45 ms, p99 = 80 ms, RSS unchanged, same 4 workers. SLO is met.

**Verdict.** `keep_optimize` for the whole app. Counter-argument: if
traffic grows 10× and worker RSS becomes the invoice, revisit a
sidecar — do not reopen a full rewrite on today's numbers.

**Why not Rust.** A/B parity across admin, permissions, and jobs would
cost months to chase a bottleneck that a day of query work removed.

## 2. Hot image / PDF endpoint — verdict: `pyo3_extension` or a Rust microservice

**Context.** The same kind of Python (or Node) app is otherwise fine,
but one route renders PDFs or thumbnails synchronously. Users feel it;
workers stall.

**Stage 0 (example numbers).**

- The CRUD routes: p95 = 40 ms, comfortable CPU
- `POST /render` (2–8 MB images or a 20-page PDF): p95 = 1.8 s, p99
  = 4 s; one worker pegged at 100% CPU per request
- A profiler attributes >90% of on-CPU time in that handler to the
  render kernel, not to Django/Express or SQL
- Peak of 15 concurrent renders evicts other requests from the pool

**Challenge (abridged).** A full rewrite of the app would move a lot
of code that is not on this path. Extracting the kernel keeps admin,
auth, and ORM in place. Need output parity (visual / checksums with a
documented epsilon) and a timeout policy. Cheaper fixes already
tried: a queue helps fairness but not cost-per-render or p95 for the
caller who waits. Assumption at risk: "a microservice is simpler than
PyO3" — pick based on ops, not habit.

**Verdict, two acceptable shapes.**

- **`pyo3_extension`** (or `napi-rs` on Node): the kernel is compiled,
  the Python/TS API stays stable, the app remains one unit. Prefer
  this when the team wants to keep a single deployable and the FFI
  boundary is small.
- **`rewrite_rust_axum`** as a small render service behind the existing
  app (`hybrid_strangler` at the route): prefer this when you want
  process isolation, a separate timeout/CPU quota, or to scale
  renders independently of the web pool.

**Counter-argument.** FFI or a second service is real operational
cost. If volume is low, buying two more workers and making the route
async (queue + email the file) may still be cheaper — but that
changes the product (sync → async) and must be an explicit choice.

**Parity.** N deterministic fixtures; compare hashes or a documented
image/PDF epsilon. Shadow only if the render is side-effect free.

## 3. POS sync service — verdict: `hybrid_strangler`

**Context.** A live point-of-sale: in-store terminals, payments,
inventory, and a cloud sync that pushes catalogs down and sales up.
The request is "rewrite the POS in Rust." See also
[pos_checklist.md](pos_checklist.md).

**Stage 0 (example numbers).**

- Sale posting on the terminal is fine offline (local queue); the
  pain is sync: p95 = 2.5 s on catalog pull, occasional stalled
  queues, and a 400 MB desktop helper always resident
- Payments and tax calculations have no current SLO miss
- Team is fluent in the current stack; nobody has operated Rust in
  production; a payment bug is unacceptable

**Challenge (abridged).** A big-bang rewrite of sales, payments, and
inventory fails questions 4, 6, and 7. The measured problem is the
sync path and a heavy helper, not the register loop. Cheaper fixes
(indexes on sync cursors, compression, delta catalogs) should be
tried, but the helper's RSS and the desire for a local agent on the
terminal may still justify a bounded rewrite. Assumption at risk:
"we can peel just sync and then everything else will follow" — the
blueprint must allow sync to stay the *only* Rust piece.

**Verdict.** `hybrid_strangler`:

- Keep the current app on sales, payments, inventory, and tax
  (exact decimals stay where they already work).
- Put a proxy or a local agent in front; rewrite the sync (and,
  if measured, the hardware bridge) as a small Axum service.
- Share the database with backward-compatible schema changes only.
- Idempotency keys, conflict rules, and chaos tests on reconnect
  are in scope for the new sync, not a reason to rewrite checkout
  on day one.

**Counter-argument.** Two stacks on a store LAN are operationally
harder. If the cheap cursor/index work already makes catalog pull
meet the SLO and the helper's RAM is acceptable, fall back to
`keep_optimize` and do not introduce Rust at all.

**Go/no-go.** Proceed on further slices only if sync parity holds,
no double-charge or inventory drift is observed, and the cost model
still makes sense. Otherwise **hold the hybrid**.
