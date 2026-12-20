# Layer 4 — Verification, Parity & Security

Prove behavioral equivalence, measure blast radius and benchmarks, and audit security before cutover.

| Playbook | When to open |
| --- | --- |
| [blast-radius](blast-radius/PLAYBOOK.md) | Map downstream callers, shared tables, queues, and failure impact before cutting over. |
| [parity-and-shadow-testing](parity-and-shadow-testing/PLAYBOOK.md) | Run A/B response diffing, shadow traffic replay, and canary verification. |
| [contract-testing](contract-testing/PLAYBOOK.md) | Verify consumer/provider HTTP and schema contracts across old and new services. |
| [migration-security-review](migration-security-review/PLAYBOOK.md) | Audit auth/session parity, FFI/unsafe boundaries, secrets, and input validation during migration. |
| [security-audit](security-audit/PLAYBOOK.md) | Perform deep vulnerability hunting and diff review on migrated code. |
| [security-threat-model](security-threat-model/PLAYBOOK.md) | Build a structured threat model for new boundaries, proxies, or data flows. |
| [principle-prove-it-works](principle-prove-it-works/PLAYBOOK.md) | Enforce live end-to-end verification evidence before claiming any phase is done. |
| [tdd](tdd/PLAYBOOK.md) | Drive parity and domain logic with red-green-refactor test discipline. |
| [benchmark-checklist](benchmark-checklist/PLAYBOOK.md) | Vet latency, throughput, and memory benchmarks to avoid invalid before/after comparisons. |
