# Layer 2 — Architecture, Interfaces & Data

Design target boundaries, ADRs, ICDs/RFCs, API contracts, expand-contract DB migrations, and idiomatic Rust/Go patterns.

| Playbook | When to open |
| --- | --- |
| [architect](architect/PLAYBOOK.md) | Sketch target types, module boundaries, and trait/interface signatures before coding. |
| [hexagonal-architecture](hexagonal-architecture/PLAYBOOK.md) | Isolate domain core from HTTP/DB/queue adapters with ports and adapters. |
| [c4-architecture](c4-architecture/PLAYBOOK.md) | Produce Context/Container/Component diagrams for before/after system views. |
| [documentation-and-adrs](documentation-and-adrs/PLAYBOOK.md) | Record Architecture Decision Records (ADRs) for stack choices, gap exits, and trade-offs. |
| [system-icd-and-rfc](system-icd-and-rfc/PLAYBOOK.md) | Write formal Interface Control Documents (ICDs) and RFCs for cross-service boundaries. |
| [api-and-interface-design](api-and-interface-design/PLAYBOOK.md) | Design or preserve HTTP/gRPC API contracts, pagination, error payloads, and versioning. |
| [database-migrations](database-migrations/PLAYBOOK.md) | Plan zero-downtime expand-contract schema migrations and dual-write safety. |
| [deprecation-and-migration](deprecation-and-migration/PLAYBOOK.md) | Plan phased API/feature deprecation, caller migration, and safe sunsetting. |
| [working-with-legacy-code](working-with-legacy-code/PLAYBOOK.md) | Introduce seams, characterization tests, and safe strangler-fig boundaries in untested legacy code. |
| [rust-go-design-patterns](rust-go-design-patterns/PLAYBOOK.md) | Map OOP/framework patterns (DI, observers, strategies, state machines) to idiomatic Rust and Go. |
| [golang-design-patterns](golang-design-patterns/PLAYBOOK.md) | Apply idiomatic Go concurrency, functional options, error handling, and package design. |
