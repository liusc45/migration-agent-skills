# JPA / Hibernate -> SQLx

SQLx runs explicit SQL. Every implicit Hibernate behavior (schema generation, naming, ID generation, lazy loading, cascades, dirty checking) must be discovered from the **real database schema** and the observed SQL, then reproduced deliberately.

## 1. Inspect the real schema first

Never infer the physical schema only from annotations. With the Java app started once against a copy of the database:

```sql
-- MySQL
SHOW TABLES;
SHOW CREATE TABLE <table>;
SELECT TABLE_NAME, CONSTRAINT_NAME, CONSTRAINT_TYPE FROM information_schema.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA = DATABASE();
-- PostgreSQL
\dt
\d <table>
```

Enable SQL logging during golden-master capture (`spring.jpa.show-sql=true` or `logging.level.org.hibernate.SQL=debug`) to see generated joins, sequence reads and write patterns.

## 2. Entity and mapping rules

| JPA / Hibernate | SQLx / Rust | Notes |
| --- | --- | --- |
| `@Entity` class | `struct` with `#[derive(sqlx::FromRow)]` plus serde derives for the API shape, or separate row and DTO structs | Keep JSON names identical to Jackson output. |
| `@Table(name = "...")`, `@Column(name = "...")` | Explicit table/column names in SQL | Without them, names come from the naming strategy (section 5). |
| `@Id` + `@GeneratedValue` | Read back generated keys: `LAST_INSERT_ID()` (MySQL) or `RETURNING id` (PostgreSQL), or the sequence table logic (section 4) | Strategy matters. |
| `GenerationType.IDENTITY` | DB auto-increment / identity column | MySQL `AUTO_INCREMENT`, PostgreSQL identity/serial. |
| `GenerationType.SEQUENCE` | Native sequence on PostgreSQL/Oracle; **emulated sequence tables on MySQL** (section 4) | |
| `GenerationType.AUTO` / default | Depends on provider and dialect/version | Hibernate 6 changed defaults (for example sequence-style generation). Check the actual column definition. |
| Nullable columns, `optional` | `Option<T>` fields | Serialize as `null` when Java did. |
| `@Enumerated(EnumType.STRING / ORDINAL)` | Rust `enum` with matching string or integer storage | Ordinal depends on declaration order. |
| `BigDecimal` columns | `rust_decimal::Decimal` (SQLx feature) | Preserve scale. |
| `LocalDate`, `LocalDateTime`, `Instant` | `time` or `chrono` types | Match JSON format and time zone handling (`serverTimezone` in JDBC URL). |
| `boolean` / `Boolean` on MySQL | `TINYINT(1)` | Map carefully. |

## 3. Relationships

| Mapping | Physical effect to verify | Rust handling |
| --- | --- | --- |
| `@OneToOne` + `@JoinColumn` | Hibernate normally adds a **UNIQUE** constraint on the foreign-key column, so one parent row can be referenced by only one child. A second child with the same parent fails with a duplicate-key error (often 500 in the API). It is frequently a modeling mistake meant to be `@ManyToOne`. | Read the constraint from `SHOW CREATE TABLE`. In phase 1 reproduce the failure; in phase 2 the user may approve changing to one-to-many via expand-contract. |
| `@ManyToOne` | Foreign key column on the owning side, no unique constraint | Join or second query as Java did. |
| `@OneToMany` / `@ManyToMany` | Join column or join table | Explicit SQL; preserve collection order only if `@OrderBy`/`@OrderColumn` exists. |
| Fetch type | `@ManyToOne`/`@OneToOne` are EAGER by default; `@OneToMany`/`@ManyToMany` are LAZY | Nested JSON includes eager relations. Lazy relations accessed outside a transaction cause `LazyInitializationException` unless loaded. |
| Lazy loading / N+1 | Lists that touch lazy relations issue one query per row | SQLx has no lazy loading: write an explicit JOIN or a batched `WHERE id IN (...)`. Keep the response identical. |
| Cascade (`CascadeType.ALL`, `REMOVE`), `orphanRemoval` | Writes/deletes propagate to children | Reproduce with explicit statements inside one transaction. |
| `ON DELETE` behavior / FK constraints | Deleting a parent referenced by children fails (often 500) | Reproduce status in phase 1. |
| Dirty checking | Managed entities are updated on flush without an explicit `save` | Make writes explicit. |
| `save` semantics | `save` persists new entities or merges detached ones; a client-supplied id can update an existing row | Reproduce in phase 1. |

## 4. MySQL + Hibernate specifics

- **`spring.jpa.hibernate.ddl-auto=update`** means Hibernate creates or alters tables at startup and there are usually no versioned migrations or rollback. The schema is whatever Hibernate produced over time. Rust has no automatic DDL: during migration Rust must **not** create or alter tables. Export the schema (`mysqldump --no-data` or `SHOW CREATE TABLE`) and, once Java no longer owns it, adopt versioned migrations.
- **`ddl-auto` values:** `none`/`validate` leave schema alone; `update` alters; `create`/`create-drop` recreate (data loss). Record the value per profile.
- **`GenerationType.SEQUENCE` on MySQL:** MySQL has no sequences (before 8.0 and not used by Hibernate), so Hibernate emulates them with **sequence tables**, commonly named `<entity>_seq` or `<table>_seq` with a `next_val` column. With pooled optimizers, Hibernate reserves blocks of ids, so ids are not necessarily consecutive and gaps appear. Inspect the sequence tables and their increment.
- **ID strategy for Rust:**
  1. If Java and Rust write to the **same** database during coexistence, Rust must allocate ids the same way Hibernate does (read and update the sequence table with proper locking), or ids collide. This is risky; document it in an ADR.
  2. For A/B parity, give each implementation its **own database** with an identical schema, and normalize generated ids in comparisons when needed.
- **Other MySQL details:** default charset/collation affects case-insensitive comparisons and unique constraints; `DATETIME` vs `TIMESTAMP`; `TINYINT(1)` booleans; `sql_mode` (strict mode) changes whether invalid data errors or is truncated.

## 5. Hibernate naming conventions

Without explicit `@Table`/`@Column` names, Spring Boot applies:

- **Implicit naming strategy** (`SpringImplicitNamingStrategy`): derives names from entity and property names; join tables/columns for relations.
- **Physical naming strategy**: Boot 2.x and 3.x use `CamelCaseToUnderscoresNamingStrategy` by default, converting `camelCase` to `snake_case` (`ownerName` -> `owner_name`); older Boot 1.x used a different strategy.
- Custom strategies (`hibernate.physical_naming_strategy`, `hibernate.implicit_naming_strategy`) or a global naming configuration override the defaults.

Check `information_schema` for actual table and column names, including case (MySQL table-name case sensitivity depends on the OS and `lower_case_table_names`). JSON field names follow Java property names, not column names; keep them separate in the mapping.

## 6. Repositories: `JpaRepository` -> SQLx

| Spring Data | SQLx |
| --- | --- |
| `findAll()` | `SELECT ... FROM t` (no implicit ordering) |
| `findById(id)` | `SELECT ... WHERE id = ?`, `fetch_optional` -> `Option` |
| `save(entity)` | `INSERT` or `UPDATE` chosen explicitly; fetch generated id |
| `deleteById(id)` | `DELETE ... WHERE id = ?`; `deleteById` on a missing id throws `EmptyResultDataAccessException` in Spring Data JPA (often 500). Check affected rows and reproduce. |
| `existsById`, `count` | `SELECT EXISTS(...)`, `SELECT COUNT(*)` |
| Derived queries (`findBySpeciesAndBreed`) | Write the equivalent `WHERE` with the same case sensitivity/collation |
| `@Query` JPQL / native SQL | Translate JPQL to SQL against physical names |
| `Pageable` / `Sort` | `LIMIT ? OFFSET ?` + `ORDER BY`; reproduce the Spring `Page` JSON shape (`content`, `totalElements`, `totalPages`, ...) if exposed |
| Specifications / Criteria | `QueryBuilder` with bound parameters; never concatenate user input into SQL |
| Custom repository implementations | Repository module functions |

Use bound parameters everywhere. Compile-time checked macros (`query!`, `query_as!`) need a reachable database or a committed `.sqlx` offline cache (`cargo sqlx prepare`).

## 7. Migrations: Flyway / Liquibase -> `sqlx::migrate!`

- If the project uses Flyway (`db/migration/V*__*.sql`) or Liquibase (`db/changelog/`), keep those SQL files as the schema history and do not rewrite applied migrations.
- `sqlx::migrate!("./migrations")` embeds migrations in the binary. If both Java and Rust may run migrations during coexistence, keep **one** migration owner (normally the existing Flyway/Liquibase until cutover) and let Rust only read the schema.
- If the schema came from `ddl-auto`, create a baseline migration from the exported schema before Rust takes ownership.
- During A/B tests, apply the same schema to both databases.

## 8. Credentials and connection pool

- Read DB host, port, database, user and password from environment variables or a secret store; never hard-code them in compose files, source or docs. Redact secrets in reports.
- Do not reuse credentials committed to the repository; rotate them if they were exposed.
- Do not run the application as the database `root`/superuser; use a least-privilege user (phase 2 if phase 1 must match behavior exactly).
- Do not expose the database port publicly unless required.
- Map HikariCP settings deliberately: `maximum-pool-size` (Hikari default 10) -> `max_connections`; connection timeout; idle timeout; max lifetime. SQLx defaults differ.
- JDBC URL options (`serverTimezone`, `useSSL`, `createDatabaseIfNotExist`, `characterEncoding`) must be translated to SQLx connection options; Rust must not create databases implicitly unless approved.
