# Layer 4 — Verification, Parity & Security

Prove behavioral equivalence, measure blast radius and benchmarks, and audit security before cutover.

| Playbook | When to open |
| --- | --- |
| [blast-radius](blast-radius/PLAYBOOK.md) | Map downstream callers, shared tables, queues, and failure impact before cutting over. |
| [parity-and-shadow-testing](parity-and-shadow-testing/PLAYBOOK.md) | Run A/B response diffing, shadow traffic replay, and canary verification. |
| [contract-testing](contract-testing/PLAYBOOK.md) | Pact-JS v16 / Pact Broker / Schemathesis v4 consumer-provider CI gates when external consumer teams deploy independently (use parity-and-shadow-testing for old-vs-new equivalence). |
| [migration-security-review](migration-security-review/PLAYBOOK.md) | Canonical pre-cutover security gate for every migration: trust boundaries (FFI, proxy, dual-auth, shared DB, shadow logs), hash compatibility, OWASP survival, and transition threat table. |
| [security-audit](security-audit/PLAYBOOK.md) | Deep source-first vulnerability & diff review, plus Desktop/IPC/Client-Side/Supply-Chain companions (complements mandatory migration-security-review gate). |
| [interrogate](interrogate/PLAYBOOK.md) | Adversarial stress-test of a migration diff, prototype, or design before Go/No-Go; only findings proven by a real run survive. |
| [principle-prove-it-works](principle-prove-it-works/PLAYBOOK.md) | Enforce live end-to-end verification evidence before claiming any phase is done. |
| [tdd](tdd/PLAYBOOK.md) | Drive parity and domain logic with red-green-refactor test discipline. |
| [benchmark-checklist](benchmark-checklist/PLAYBOOK.md) | Vet latency, throughput, and memory benchmarks to avoid invalid before/after comparisons. |
