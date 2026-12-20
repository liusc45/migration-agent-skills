# Layer 2 — Architecture, Interfaces & Data

Design target boundaries, ADRs, ICDs/RFCs, API contracts, expand-contract DB migrations, and idiomatic Rust/Go patterns.

| Playbook | When to open |
| --- | --- |
| [architect](architect/PLAYBOOK.md) | Sketch target types, module boundaries, and trait/interface signatures before coding. |
| [hexagonal-architecture](hexagonal-architecture/PLAYBOOK.md) | ONLY when Evidence-Based Diagnosis proves domain logic is entangled across >=2 delivery/storage adapters AND an ADR approves Ports & Adapters; do not apply by default to simple CRUD services. |
| [c4-architecture](c4-architecture/PLAYBOOK.md) | Produce Context/Container/Component diagrams for before/after system views. |
| [documentation-and-adrs](documentation-and-adrs/PLAYBOOK.md) | Git-based doc-drift auditing and formal multi-file ADR conventions when a repo already uses docs/adr/ (otherwise use concise 10-20 line ADRs in DECISIONS.md). |
| [system-icd-and-rfc](system-icd-and-rfc/PLAYBOOK.md) | Write formal Interface Control Documents (ICDs) and RFCs for existing/strangler cross-service boundaries, shared DBs, and FFI. |
| [api-and-interface-design](api-and-interface-design/PLAYBOOK.md) | Net-new Phase-2/v2 API shapes, pagination, and atomic Idempotency-Key semantics (use system-icd-and-rfc for existing/strangler cross-service contracts). |
| [database-migrations](database-migrations/PLAYBOOK.md) | Plan zero-downtime expand-contract schema migrations and dual-write safety. |
| [deprecation-and-migration](deprecation-and-migration/PLAYBOOK.md) | Plan phased API/feature deprecation, caller migration, and safe sunsetting. |
| [working-with-legacy-code](working-with-legacy-code/PLAYBOOK.md) | Introduce seams, characterization tests, and safe strangler-fig boundaries in untested legacy code. |
| [rust-go-design-patterns](rust-go-design-patterns/PLAYBOOK.md) | Single pattern mapper for OOP/framework constructs (DI, observers, strategies, state machines) to idiomatic Rust and Go. |
