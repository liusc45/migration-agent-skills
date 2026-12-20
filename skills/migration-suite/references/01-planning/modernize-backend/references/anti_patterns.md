# Anti-Patterns

Watch for these during Challenge, blueprint, and go/no-go. Each one
has shown up in otherwise sincere migration work. If you recognize
one, name it in the write-up and correct course.

## Big-bang rewrite

Replacing a live system in one cutover ("we will ship the new stack
and turn the old one off") concentrates risk in auth, data, jobs,
and payments at the same moment. Prefer a strangler, a single
extracted kernel, or optimize-in-place. If a big-bang is truly
unavoidable (hard deadline, dying platform), the rollback plan and
parity suite must be finished first — not "we will be careful."

## Benchmarks that skip the database

Hello-world or `/health` RPS, or an in-memory stub, will flatter a
new stack and say nothing about production p95. If the limiter is
SQL, missing indexes, or the network, a language change will not
move the number that matters. Rebuild the benchmark with
production-like payloads, auth, cache behavior, and the real schema
before it is allowed to drive a verdict.

## Ignoring team skills

A stack the current team cannot operate becomes an on-call and
hiring problem, even if the binary is small. Score "team skills"
honestly in the decision matrix. A slightly slower option the team
already ships may beat a faster one they will struggle to debug at
3 a.m. Training time belongs in the cost model.

## Losing admin or tooling

Django Admin, Rails Active Admin, Laravel Nova, Spring Boot
Actuator, internal management commands, reporting, and one-off
scripts are easy to leave out of a "core API" rewrite. Someone still
has to refund an order and patch a row. Either keep the old admin
on the shared database, or budget a replacement in the blueprint.
"We will get to admin later" is a hidden cost, not a plan.

## Other frequent mistakes

- **Migrating for consistency.** Rewriting a working ML pipeline,
  CMS, or admin "so everything is Rust" does not survive Challenge.
- **Using the pre-optimization baseline to justify a rewrite.**
  Cheap fixes were tried and improved the number; the rewrite must
  beat the *new* baseline.
- **No rollback, or schema changes that prevent one.** Dropping
  columns before the old app is retired turns a proxy revert into
  a data incident. See [web_backend.md](web_backend.md) §10.
- **IEEE `f64` for money, tax, or inventory.** Use exact decimals.
- **Lab-only parity.** Fixture tests without shadow traffic or a
  canary miss whole classes of bug. See
  [observability_rollout.md](observability_rollout.md).
- **Auth hash incompatibility.** A mass password reset is a product
  event, not an implementation detail.
- **Unbounded self-heal or scope creep.** After five failed test or
  parity iterations, record the gap and stop. Do not peel the next
  route to "make the project look alive."
- **Counting hoped-for infra savings as guaranteed.** Re-run
  [cost_model.md](cost_model.md) on measured RSS and instance shape.
- **Permanent accidental hybrid.** A strangler without a sunset
  condition (or an explicit "hold the hybrid" decision) leaves two
  stacks forever, with the ongoing cost never revisited.
- **`unsafe`, debug, or wide CORS "just for the canary."** Temporary
  holes become production holes. Hold the
  [security_review.md](security_review.md) bar on canary traffic too.
- **Assuming the JVM / .NET / Go service is slow because it is not
  Rust.** Measure; those stacks are often limited by SQL or are
  already faster on throughput than a first port. See
  [stacks.md](stacks.md).
