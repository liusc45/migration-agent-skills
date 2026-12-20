# Layer 5 — Learning, Postmortems & Engineering Principles

Capture lessons learned, run blameless postmortems, and apply safe migration principles.

| Playbook | When to open |
| --- | --- |
| [self-improving-agent](self-improving-agent/PLAYBOOK.md) | Record recurring migration pitfalls and reusable patterns into durable project notes. |
| [postmortem-writing](postmortem-writing/PLAYBOOK.md) | Write structured incident/rollback postmortems if a cutover or canary fails. |
| [reflect](reflect/PLAYBOOK.md) | Review the migration session to extract concrete process improvements. |
| [correct](correct/PLAYBOOK.md) | Identify and eliminate repeated agent mistakes during multi-phase migrations. |
| [principle-attack-the-premise](principle-attack-the-premise/PLAYBOOK.md) | Challenge unverified assumptions when a migration path feels forced or keeps hitting friction. |
| [principle-fix-root-causes](principle-fix-root-causes/PLAYBOOK.md) | Trace parity bugs or regressions to root causes instead of patching symptoms. |
| [principle-migrate-callers-then-delete-legacy-apis](principle-migrate-callers-then-delete-legacy-apis/PLAYBOOK.md) | Sequence caller cutover before deleting legacy endpoints, schemas, or shims. |
| [principle-sequence-verifiable-units](principle-sequence-verifiable-units/PLAYBOOK.md) | Break migrations into small, independently verifiable and reversible waves. |
| [principle-make-operations-idempotent](principle-make-operations-idempotent/PLAYBOOK.md) | Ensure data backfills, dual-writes, jobs, and rollout scripts are safely retryable. |
