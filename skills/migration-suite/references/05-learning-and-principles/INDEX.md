# Layer 5 — Learning, Postmortems & Engineering Principles

Capture lessons learned, run blameless postmortems, and apply safe migration principles.

| Playbook | When to open |
| --- | --- |
| [postmortem-writing](postmortem-writing/PLAYBOOK.md) | Write structured incident/rollback postmortems if a cutover or canary fails. |
| [correct](correct/PLAYBOOK.md) | Turn repeated migration/agent mistakes into structural checks (architecture, types, lints, tests). |
| [principle-attack-the-premise](principle-attack-the-premise/PLAYBOOK.md) | Challenge unverified assumptions when a migration path feels forced or keeps hitting friction. |
| [principle-fix-root-causes](principle-fix-root-causes/PLAYBOOK.md) | Trace compiler, clippy, or parity failures to root causes instead of patching symptoms. |
| [principle-sequence-verifiable-units](principle-sequence-verifiable-units/PLAYBOOK.md) | Break migrations into small, independently verifiable and reversible waves. |
| [principle-make-operations-idempotent](principle-make-operations-idempotent/PLAYBOOK.md) | Ensure data backfills, dual-writes, jobs, and rollout scripts are safely retryable. |
