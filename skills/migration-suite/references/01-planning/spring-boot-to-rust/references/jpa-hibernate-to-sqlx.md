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
| `save` semantics | `save` persists new entities or merges detached ones; a client-supplied id can update an existing row. `save` decides by `isNew()`: a `null` id means persist (a new sequence id is generated). With a non-null id it calls `merge`: if the row exists it is fully overwritten; **if the row does not exist, Hibernate inserts a new row with a newly generated id** (the supplied id is not kept) while the caller's object keeps its original id. On `POST`/`PUT` this creates a ghost row, and a following `findById(originalId)` finds nothing. Hibernate 6.6+ (Boot 3.4+) changed this and throws `StaleObjectStateException`/`OptimisticLockException` instead. `merge` of a relation without cascade that references a transient object (nested object with `null` id) fails with `TransientPropertyValueException` (500); a nested object with an existing id only sets the FK and does not update the referenced row | Reproduce per endpoint and version in phase 1; check the table state after each write. |

## 4. MySQL + Hibernate specifics

- **`spring.jpa.hibernate.ddl-auto=update`** means Hibernate creates or alters tables at startup and there are usually no versioned migrations or rollback. The schema is whatever Hibernate produced over time. Rust has no automatic DDL: during migration Rust must **not** create or alter tables. Export the schema (`mysqldump --no-data` or `SHOW CREATE TABLE`) and, once Java no longer owns it, adopt versioned migrations.
- **`ddl-auto` values:** `none`/`validate` leave schema alone; `update` alters; `create`/`create-drop` recreate (data loss). Record the value per profile.
- **`GenerationType.SEQUENCE` on MySQL:** MySQL has **no native sequences in any version, including 8.x** (MariaDB 10.3+ does), and Hibernate does not use them anyway, so Hibernate emulates them with **sequence tables** with a `next_val` column. Table naming depends on the Hibernate version:
  - **Hibernate 5** (Boot 2.x): by default one shared table `hibernate_sequence`.
  - **Hibernate 6** (Boot 3.x/4.x): by default one table per entity, `<entity>_seq` / `<table>_seq` (for example `duenio_seq`), unless `@SequenceGenerator` overrides it.
- **Pooled optimizer (default, `allocationSize = 50`):** the stored `next_val` is the **upper bound (hi)** of the block, not the next id.
  1. Hibernate reads `next_val` with `SELECT next_val FROM <t>_seq FOR UPDATE` and writes `next_val + 50`.
  2. Reading `N` grants the block **`[N-49, N]`**, which Hibernate hands out in memory.
  3. On a freshly created table (`next_val = 1`) the first read returns 1 and Hibernate reads again, so the first block is `[1, 50]` and the table ends at 51.
  4. Sequence allocation runs in its **own transaction**, separate from the business transaction, so rolled-back writes still consume ids.
  5. Gaps appear after restarts, because unused ids of the in-memory block are lost.
- Inspect the sequence tables, their rows and their increment (`SELECT * FROM <t>_seq`).
- **Hibernate 6 pooled-sequence protocol for a Rust allocator** (needed when Java may write to the same database, now or after a rollback to Java):
  - Do, in a dedicated transaction: `SELECT next_val FROM duenio_seq FOR UPDATE`, then `UPDATE duenio_seq SET next_val = ? WHERE next_val = ?`.
  - If the read value is `N > 1`, hand out `[N-49, N]` and set `next_val = N + 50`.
  - If `N = 1`, set it to 2 and read again, reproducing Hibernate's initial double read.
  - Keep the block in memory (behind a mutex) until exhausted.
- **Never** advance `next_val` by 1 per insert: if Java later reads that value as a block upper bound, it re-issues ids already used (duplicate primary keys) or even negative ids. If step-1 allocation is chosen anyway, restrict it to databases Java will never touch again and record it as an approved difference.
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
| `deleteById(id)` | `DELETE ... WHERE id = ?`. Behavior on a **missing id depends on the Spring Data JPA version**: in 2.x (Boot 2.x) it throws `EmptyResultDataAccessException` (often 500); in **3.0+ (Boot 3.x/4.x)** `SimpleJpaRepository.deleteById` does `findById(id).ifPresent(this::delete)`, so a missing id is a silent no-op and the endpoint returns its normal success response (200). Verify in the bundled `spring-data-jpa-*.jar` or at runtime, check affected rows, and reproduce. |
| `existsById`, `count` | `SELECT EXISTS(...)`, `SELECT COUNT(*)` |
| Derived queries (`findBySpeciesAndBreed`) | Write the equivalent `WHERE` with the same case sensitivity/collation |
| `@Query` JPQL / native SQL | Translate JPQL to SQL against physical names |
| `Pageable` / `Sort` | `LIMIT ? OFFSET ?` + `ORDER BY`; reproduce the Spring `Page` JSON shape (`content`, `totalElements`, `totalPages`, ...) if exposed |
| Specifications / Criteria | `QueryBuilder` with bound parameters; never concatenate user input into SQL |
| Custom repository implementations | Repository module functions |

Use bound parameters everywhere. Choose the query style deliberately:
- **Runtime queries** (`sqlx::query`, `sqlx::query_as::<_, Row>(..)`) compile without a database and without a `.sqlx` cache. Prefer them for migrations and CI where no DB is available; SQL mistakes then surface in tests against a real DB.
- **Compile-time checked macros** (`query!`, `query_as!`) catch SQL errors at build time but need a reachable database or a committed `.sqlx` offline cache (`cargo sqlx prepare`).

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
- JDBC URL options (`serverTimezone`, `useSSL`, `createDatabaseIfNotExist`, `characterEncoding`) must be translated to SQLx connection options; Rust must not create databases implicitly unless approved. `sqlx::mysql::MySqlConnectOptions` has **no `createDatabaseIfNotExist` equivalent**: create the database through provisioning (for example `MYSQL_DATABASE` in Compose or an init script). `serverTimezone` has no direct option either; if timestamps matter, run `SET time_zone = '+00:00'` in `after_connect`.
- **Database TLS is never "documented only":** JDBC `useSSL` / `sslMode` must map to SQLx TLS. If the database requires TLS (for example `ssl-mode=REQUIRED`) or a production database is targeted, enable the SQLx TLS feature in `Cargo.toml` (`tls-rustls` or `tls-native-tls`) and the matching connect options, and verify it builds (`cargo check`, `clippy`, `test`); otherwise keep it as a blocking **High** finding for the security review until resolved. Only an explicit user waiver for a local-only toy target allows otherwise.
