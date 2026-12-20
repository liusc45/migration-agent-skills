# Layer 2 — Architecture, Interfaces & Data

Design target boundaries, ADRs, ICDs/RFCs, expand-contract DB migrations, and idiomatic Rust/Go patterns.

| Playbook | When to open |
| --- | --- |
| [system-icd-and-rfc](system-icd-and-rfc/PLAYBOOK.md) | Expand each Etapa 0 seam data contract into a formal ICD entry, and write RFCs for split decisions, shared DBs and FFI. |
| [database-migrations](database-migrations/PLAYBOOK.md) | Plan zero-downtime expand-contract schema migrations and dual-write safety. |
| [deprecation-and-migration](deprecation-and-migration/PLAYBOOK.md) | Retire the legacy side and migrate remaining callers after cutover sign-off. |
| [working-with-legacy-code](working-with-legacy-code/PLAYBOOK.md) | Introduce seams, characterization tests, and safe strangler-fig boundaries in untested legacy code. |
| [rust-go-design-patterns](rust-go-design-patterns/PLAYBOOK.md) | Single pattern mapper for OOP/framework constructs (DI, observers, strategies, state machines) to idiomatic Rust and Go. |
