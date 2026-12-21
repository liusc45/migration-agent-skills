# Layer 4 — Verification, Parity & Security

Prove behavioral equivalence, validate benchmarks, and audit security before cutover.

| Playbook | When to open |
| --- | --- |
| [parity-and-shadow-testing](parity-and-shadow-testing/PLAYBOOK.md) | Run A/B response diffing, shadow traffic replay, and canary verification, seam data-contract parity, the before/after performance & observability gate (OpenTelemetry + oha/k6 p50/p95/p99 and error rate), and the independent adversarial pass. |
| [contract-testing](contract-testing/PLAYBOOK.md) | Pact-JS v16 / Pact Broker / Schemathesis v4 consumer-provider CI gates when external consumer teams deploy independently (use parity-and-shadow-testing for old-vs-new equivalence). |
| [migration-security-review](migration-security-review/PLAYBOOK.md) | Canonical pre-cutover security gate for every migration: trust boundaries (FFI, proxy, dual-auth, shared DB, shadow logs), hash compatibility, OWASP survival, and transition threat table. |
| [security-audit](security-audit/PLAYBOOK.md) | Deep source-first vulnerability & diff review, plus Desktop/IPC/Client-Side/Supply-Chain companions (complements mandatory migration-security-review gate). |
| [benchmark-checklist](benchmark-checklist/PLAYBOOK.md) | Vet latency, throughput, and memory benchmarks to avoid invalid before/after comparisons. |
