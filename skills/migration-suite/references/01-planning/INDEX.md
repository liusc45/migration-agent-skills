# Layer 1 — Planning, Inventory & Challenge

Measure baselines, challenge the premise, select concrete target frameworks with a counter-proposal, and classify non-1:1 capabilities before any code is changed.

| Playbook | When to open |
| --- | --- |
| [modernize-backend](modernize-backend/PLAYBOOK.md) | Backend modernization baseline, Challenge stage, Framework Selector + Counter-Proposal, Laravel <-> Go/Rust playbook, PHP / Laravel / CodeIgniter -> Rust playbook, desktop app migration playbook (Tauri v2, Wails, Dioxus, GPUI, native Rust GUI), cost model, go/no-go gate. |
| [codeigniter-to-rust](codeigniter-to-rust/PLAYBOOK.md) | CodeIgniter 3 or 4 (PHP) -> Rust: CI version detection (never mixing CI3 and CI4), baseline and public-surface parity judge, Axum + SQLx + Tower vs Loco.rs vs optimize in place, four-bucket plan and user gate, strangler-fig coexistence of sessions/CSRF/DB, security and Go/No-Go cutover. |
| [spring-boot-to-rust](spring-boot-to-rust/PLAYBOOK.md) | Spring Boot 2.x/3.x/4.x (Java 17/21/25 LTS) -> Rust: version detection (Boot, Java, Maven/Gradle, MySQL/PostgreSQL), baseline (RSS, p99, cold start, image size), HTTP contract inventory with parity bugs, Axum + SQLx vs Loco.rs vs optimize JVM in place, user plan gate, phase 1 strict 1:1 parity and phase 2 behind a flag, Spring -> Axum and JPA/Hibernate -> SQLx mappings (ddl-auto, *_seq tables, naming), differential tests, strangler-fig and benchmarks. |
| [paradigm-migration-planner](paradigm-migration-planner/PLAYBOOK.md) | Any non-1:1 migration (languages, frameworks, platforms, data stores): 4-bucket classification, gap exits, ADRs, plan-validation gate. |
| [how](how/PLAYBOOK.md) | Trace how an existing legacy system actually works end-to-end before planning changes. |
| [why](why/PLAYBOOK.md) | Understand historical design reasons behind legacy code before removing or redesigning it. |
| [interrogate](interrogate/PLAYBOOK.md) | Surface hidden requirements, implicit contracts, and edge cases with targeted questions. |
| [sharpen](sharpen/PLAYBOOK.md) | Turn a vague migration request into concrete, verifiable scope and acceptance criteria. |
