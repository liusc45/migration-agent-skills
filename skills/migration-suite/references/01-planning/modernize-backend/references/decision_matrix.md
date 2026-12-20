# Decision Matrix

Score each *component* (a bounded service, module, or route group), not the
whole company at once. Use Stage 0 measurements and the Challenge write-up.
A high total does **not** automatically mean "rewrite in Rust." It means "do
not leave this component unexamined."

## Dimensions (score 1–5 each)

| Dimension | 1 | 3 | 5 |
| :-------- | :- | :- | :- |
| Load / hot path | Rare, not on the user-critical path | Periodic or internally important | Tight loop, checkout, or always-on high RPS |
| RAM / CPU cost | Comfortable headroom, cheap hardware | Growing, or already a noticeable bill | Dominates the invoice or evicts neighbors |
| Team skills | Strong in the current stack, little target-stack experience | Mixed | The team already ships the target stack in production |
| Library ecosystem | Critical libs exist only (or far better) in the current language (especially AI/ML) | Some gaps, with acceptable substitutes | Target stack is at least as good for this component |
| Risk | Payments, inventory, auth, migrations, compliance | Internal tools with a rollback path | Isolated, easy to shadow and revert |
| Time | A rewrite would take months | A slice is weeks | Days, or the optimize-in-place path is even shorter |
| Maintainability | Two stacks would hurt more than they help | Neutral | The change would simplify operations or on-call |

**Scoring guidance:** invert *Risk* and *Time* so that 5 means "safer / cheaper
to change," not "higher risk." Call this out in the log so readers are not
confused. For ecosystem, **default AI/ML, notebooks, and model serving to
stay in Python** (score the Rust/Go ecosystem low unless a specific kernel
was measured).

Write a 2–4 sentence justification and a counter-argument next to the scores.
Log them with `log-component`.

## How to pick a verdict

Apply this in order. Stop at the first fit that survives Challenge:

1. **`do_nothing`** — no measured problem, or the cheaper-fix bar was not
   even attempted, or 6–12 months of inaction is acceptable.
2. **`keep_optimize`** — the limiter is queries, indexes, N+1, caching,
   workers (gunicorn/uvicorn), pool size, or a compatible runtime (PyPy).
   Re-measure. Many backends end here.
3. **`pyo3_extension`** — a single hot kernel (encoding, pricing inner loop,
   image thumbnailing) is the CPU cost, and the rest of the app should stay
   in Python. Use PyO3 + maturin, keep the Python API stable, A/B the output.
4. **`rewrite_rust_axum`** — a small, well-bounded, high-load service:
   webhooks, a proxy, a local hardware agent, a read-heavy sidecar. You want
   a small binary and full control. You will hand-build auth, jobs, and
   structure if they appear later.
5. **`rewrite_rust_loco`** — the *core* backend needs models, migrations,
   auth, mailers, and background jobs, and the team is ready to move that
   core. Loco (Axum + SeaORM) is the Rails/Django-shaped option. Do not use
   it for a three-endpoint sidecar.
6. **`hybrid_strangler`** — the system is large and live. Keep the current
   app on the high-risk domain (for a POS: sales, payments, inventory). Put
   a proxy in front. Peel low-risk routes first (catalog reads, webhooks,
   reports, hardware bridges). Share the database with backward-compatible
   schema changes. Move the core last, and only after parity.
7. **`rewrite_go`** — the team already operates Go, or the surrounding
   platform standardizes on it, and a rewrite is still justified by the
   numbers. Use the same parity, measurement, and rollback rules. Do not
   pick Go (or Rust) only to avoid the other.

## Mixing stacks

Hybrids are normal. Examples that often survive Challenge:

- Django or FastAPI for admin, CMS, and ML batch jobs; Axum for a hot API
- Loco for the new core; the existing app kept until cutover
- Python + PyO3 for a numeric kernel, unchanged views and ORM
- A React (or other) SPA stays; only the API layer is in scope unless
  measured frontend work is part of the problem

Do not rewrite a working admin or an ML pipeline "for consistency."

## Axum vs Loco (when the verdict is Rust)

- **Axum:** few endpoints, tight latency/RAM budget, no need for a bundled
  ORM/jobs/admin generator. Smaller binary, faster compile, more assembly.
- **Loco + SeaORM:** you would have reached for Django, Rails, or a "real"
  application framework. You want `loco generate`, JWT, workers, mailers,
  and a conventional layout.

Loco is built on Axum; a Loco app can still host raw Axum routes for the
hottest paths.
