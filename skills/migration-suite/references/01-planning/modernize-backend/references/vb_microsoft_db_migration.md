# Visual Basic & Microsoft Database Migration Playbook (VB6 / VBA / VB.NET + MS Access / SQL Server)

Use this playbook during **Etapa 0 — Cartografía** and **Phase 1b** when auditing or planning migrations of **VB6**, **VBA**, **VB.NET WinForms** (and VB-style C# WinForms ports), paired with **MS Access** (`.mdb`/`.accdb`) and/or **SQL Server (T-SQL)**.

> **Read-only boundary.** Etapa 0 and planning stay strictly read-only. Never execute bundled `.exe`/`.bat` files, restore backups onto live servers, or scaffold target code. All Layer 03/06 executors remain locked until explicit user approval at the plan gate.

Pair this playbook with [desktop_migration.md](desktop_migration.md) for desktop shell targets, [framework_selector.md](framework_selector.md) for target trade-offs, [cartografia.md](cartografia.md) for the Etapa 0 contract, and [../SKILL.md](../PLAYBOOK.md) for diagnosis, Challenge, and Go/No-Go gates. Refer to other suite playbooks (`paradigm-migration-planner`, `database-migrations`, `migration-security-review`, `parity-and-shadow-testing`, `security-audit`) by name.

## 1. Scope, Routing, and Applicability

Route here from Etapa 0 when desktop or macro code below uses a Microsoft data store. Confirm the engine from configuration or file contents. Reporting and COM markers are supporting evidence.

- **Desktop / macro code:** VB6 (`.vbp`, `.vbg`, `.frm`, `.bas`, `.cls`, `.ctl`, `.dsr`), Office VBA modules, legacy or modern VB.NET WinForms (`.vbproj`, `.vb`), or VB-style C# WinForms ports maintained alongside them.
- **Microsoft data stores:** MS Access Jet/ACE (`.mdb`, `.accdb`), SQL Server T-SQL scripts (`.sql`), or SQL Server backups (`.bak`).
- **Legacy reporting / COM:** Crystal Reports (`.rpt`, `crystl32.ocx`, `CrystalDecisions.*`) and third-party ActiveX/OCX controls.

In-place maintenance or security hardening without changing language/runtime still completes Etapa 0, the Challenge stage, and the four-bucket matrix before editing.

## 2. Target Stack & Mandatory Counter-Proposal

Apply migration-suite Rule 2 and the [Challenge stage](../PLAYBOOK.md). Evaluate in-place fixes first. Exclude `full_rewrite` if critical metrics are missing or ≤20% of components explain ≥80% of the pain. Record missing metrics as `unknown — measure X`.

| Path | Stack | When it wins | Key trade-offs |
| --- | --- | --- | --- |
| **Candidate modernization target (desktop)** | **Tauri v2** (Rust core) + **Vite+ (`vp`) with Bun** frontend + **SQLite** (single-user) or **PostgreSQL** (multi-station LAN) | Cross-platform need, small native binary, long-term move off 32-bit COM/OCX and legacy runtimes | Rewrites UI and reports; requires explicit handling of Crystal/ActiveX gaps. **Never use plain Vite or npm; always `vp` + Bun.** |
| **Native Rust GUI alternative** | `iced` or `Slint` (review license) over the same Rust core + SQLite/PostgreSQL | WebView cross-OS drift is unacceptable or UI is tightly custom-drawn | Smaller widget ecosystem; budget custom data-grid/print work. See [desktop_migration.md](desktop_migration.md). |
| **Mandatory counter-proposal (in-place)** | **.NET 8+ WinForms** modernization of the existing VB.NET/C# WinForms app (or supported current runtime), plus **ASP.NET Core** when moving to a web/LAN client; for VB6, harden in place first, and treat a VB6 -> .NET port as a separate rewrite comparison | Windows-only estate, existing .NET skills, low risk appetite, or pain is only security/data debt | Parameterize SQL, move secrets out of code, hash passwords, switch to short per-operation transactions, keep Windows ecosystem and supported reporting paths. |

Target engineering defaults when modernizing to Rust (record as ADRs):

- **Money and rates:** exact decimal arithmetic (`rust_decimal` + `numeric(p,s)` / integer minor units), never `f32`/`f64`.
- **Passwords:** Argon2id (`argon2`) with forced reset for plaintext or reversible storage and opportunistic rehash for verified legacy hashes.
- **Database access:** `rusqlite` (SQLite) or `sqlx` (PostgreSQL) with bound parameters only; `#![forbid(unsafe_code)]`.
- **12–24 month roadmap check:** test both Tauri v2 + `vp`/Bun and in-place fixes against 2–3 hypothetical scenarios (multi-station LAN concurrency, e-invoicing/tax compliance, cross-platform desktop) and document reversal criteria in the plan using [framework_selector.md](framework_selector.md).

## 3. Four-Bucket Crosswalk

Use the canonical suite buckets from `paradigm-migration-planner`. When stakeholder briefs use alternative action labels, record the action separately. These are typical pairings. Retirement requires approval under Bucket 3 unless a named target feature absorbs the old logic.

| Suite bucket | Typical action | Typical VB / Microsoft DB examples | Required action |
| --- | --- | --- | --- |
| **1. Direct equivalent** | `keep_optimize` | Pure CRUD forms, validation rules, rate lookup math | Port faithfully with parameterized SQL; lock with parity tests. |
| **2. Idiomatic redesign** | `rewrite_targeted` | Global `Recordset` state, connection-scoped `BeginTrans` held across UI actions, `On Error Resume Next`, `Recordset.Find`, legacy password checks, client-side `MAX+1` numbering | Redesign idiomatically (short transactions, `Result`/typed errors, Argon2id, DB sequences); record an ADR. |
| **3. Gap without equivalent** | `wrap_or_strangle` | Crystal Reports `.rpt` + `crystl32.ocx`, legacy SQL Server `.bak` archives, divergent historical `.mdb` files | **Never drop or stub silently.** Present exits (coexist/bridge, replace, or retire) for user approval. |
| **4. Target-native gain** | `retire_or_replace` | Skin OCX/`.skn` themes, trial/registry licensing OCX, `MSADODC`/bound `DataGrid`, `Regsvr32` `.bat` scripts, designer-generated CRUD stored procs | List under **"What NOT to port"** for user confirmation. |

## 4. Etapa 0 — Cartografía Markers

Inspect project files statically and cite text findings with `[relative/path/file:line]` verified via `nl -ba`. For binary evidence use `line: null` and record the offset or inspection method.

### VB6 project files (`.vbp`, `.vbg`)
- For VBA, inventory the host document or database, modules and references separately.
- `.vbg` (project group): enumerates sibling `StartupProject=` and `Project=` entries.
- `.vbp` keys to capture: `Type=` (`Exe`, `OleDll`, `OleExe`, `Control`), `Startup=` (`Sub Main` or startup form name), `IconForm=`, `Form=`, `Module=`, `Class=`, `UserControl=`, `Designer=` (`.dsr` DataEnvironment/DataReport).
- COM references and controls:
  - `Reference=*\G{GUID}#major.minor#lcid#path#name` (type libraries: ADO, DAO, RDO, Excel, custom DLLs).
  - `Object={GUID}#major.minor#0; file.ocx` (ActiveX controls: grids, data controls, Crystal Reports, skins, registration controls).
- Source file anatomy:
  - `.frm`: header + `Begin VB.Form ... End` designer block (controls, data bindings, captions, tab order), followed by event-driven VB code.
  - `.frx`: binary companion holding icons, bitmaps, list contents, and serialized control properties.
  - `.bas` (standard modules, globals, `Sub Main`), `.cls` (classes), `.ctl` (custom controls; binary companion `.ctx`), `.dsr`/`.dsx` (DataEnvironment/DataReport).

### MySQL `.frm` collision (mandatory check)
Before MySQL 8.0, multiple storage engines stored **binary table definitions** as `*.frm` (MyISAM also uses `.MYD`/`.MYI` files). They are **not** VB6 forms. Disambiguate every `.frm` before counting lines:
- Check with `file <path>` (VB6 forms are usually Windows code-page text, MySQL definitions are binary).
- Confirm VB6 header marker (`VERSION 5.00` or `Begin VB.Form` / `Begin VB.MDIForm`). Exclude MySQL `.frm` from VB6 LOC and form counts, and inventory them under the MySQL data store instead.

```bash
find . -iname '*.frm' -type f -exec file -- {} +
find . -iname '*.frm' -type f -exec grep -IilE '^Begin VB\.(MDI)?Form[[:space:]]' {} +
```

### VB.NET project files (`.vbproj`, `.sln`)
- **VS .NET 2002/2003** (ProductVersion prefixes `7.0`/`7.1`): inspect pre-MSBuild `<VisualStudioProject>` XML, `<Reference>` attributes such as `HintPath` or `Guid`, and `<Files><Include>`.
- **VS 2005** (8.0) introduced MSBuild `<Project xmlns="http://schemas.microsoft.com/developer/msbuild/2003">`. Later versions share this namespace. Inspect `<COMReference>` and assembly `<Reference>` for ADODB interop.
- **SDK-style MSBuild** (`<Project Sdk="Microsoft.NET.Sdk">`): read `TargetFramework`/`TargetFrameworks` and `UseWindowsForms` to confirm runtime and UI.
- Record `StartupObject` (form vs `Sub Main`), `RootNamespace`, `OptionExplicit`/`OptionStrict`, and redacted provider metadata from `app.config`.

### Multi-variant repositories
Legacy estates often contain parallel copies (e.g., original VB6, an updated VB6 tree, a MySQL fork, VS2002/VS2005 VB.NET ports, and a C# WinForms port) across divergent DB engines:
1. List every variant with language/runtime, UI toolkit, DB access stack, DB engine, form/module count, and report count.
2. Select **one reference variant** (most complete business surface, active schema/data) for architecture diagnosis and wave ordering.
3. Record **engine per variant** and treat sibling variants as **parity oracles** (checking business rules, edge cases, and schema differences) without merging their code.

| Variant path | Runtime / IDE | UI toolkit | Data-access layer | DB engine | Forms / modules | Reports | Role |
| --- | --- | --- | --- | --- | --- | --- | --- |
| *(most complete tree)* | VB6 / VS6 | VB6 forms + OCX | ADO 2.x (DSN) | SQL Server | *(count)* | *(count)* | Reference variant |
| *(sibling port/fork)* | VB.NET / VS2005 | WinForms | ADODB interop / SqlClient | SQL Server / MySQL / Access | *(count)* | *(count)* | Parity oracle |

## 5. VB6 / VB.NET Semantics Mapping

Audit these constructs explicitly; silent behavioral drift causes subtle production bugs:

| Construct | Legacy behavior | Risk during migration | Target mapping |
| --- | --- | --- | --- |
| `Variant` / missing `Option Explicit` | Undeclared names default to Variant in VB6/VBA unless overridden (e.g. DefType), Object in VB.NET with Option Explicit Off; runtime type coercion | Typos create zero/empty vars; mixed string/number ops | Strict static types; flag every module lacking `Option Explicit` in Etapa 0. |
| `On Error GoTo` / `On Error Resume Next` | Label-based jumps or silent error suppression | `Resume Next` hides failed commits and shows false "Saved" dialogs | `Result<T, E>` / typed errors; never swallow write/commit errors. |
| `ByRef` vs `ByVal` default | VB6 defaults to **`ByRef`**; VB.NET defaults to **`ByVal`** | Functions silently mutate caller arguments in VB6 | Pass by value/immutable ref by default; make mutation explicit (`&mut T` or return value). |
| 1-based / fixed arrays | VB6/VBA `Dim a(40)` spans 0..40 by default or 1..40 under `Option Base 1`. Explicit bounds like `Dim a(1 To N)` override it. Check `LBound`/`UBound`. | Off-by-one loops and buffer overflows | 0-based `Vec<T>` / `[T; N]` with bounds verified by unit tests. |
| `GoTo` | Unstructured jumps inside procedures | Tangled control flow and skipped cleanup | Structured loops, early returns, state enums. |
| Default control properties | In VB6 scalar contexts a TextBox can yield `.Text` and `rs!Col` can yield `rs.Fields("Col").Value`. Object contexts retain the reference. | Hidden reads/writes and late-bound field typos | Explicit typed field access and explicit view-model getters. |
| Implicit conversions (`Val`, `CCur`, `CInt`, `CStr`) | `Val("12,34")` stops at comma; `CInt` uses banker's rounding; locale-sensitive | Silent truncation and locale drift | Explicit parsers returning `Result`; explicit rounding mode (`MidpointNearestEven` vs `HalfUp`). |
| 16-bit `Integer` | VB6 `Integer` is signed 16-bit (-32,768..32,767); `Long` is 32-bit | Overflow vs VB.NET where `Integer` is 32-bit | `i32`/`i64` (or bounded domain newtypes) verified against DB column width. |
| `Currency` | Fixed-point 64-bit scaled by 10,000 (4 decimal places) | Rounding mismatch if mapped to binary float | Exact decimal (`rust_decimal::Decimal` / SQL `numeric(19,4)`). |
| Date literals (`#mm/dd/yyyy#`) | Literal syntax in VB6/Jet is US-ordered regardless of display locale | Swapped day/month when converted to strings | Typed dates (`chrono::NaiveDate`) and bound query parameters only. |
| `Null` / `Empty` / `Nothing` | `Null` = DB null (propagates), `Empty` = uninit Variant, `Nothing` = null object | Wrong coalescing (`Nz` vs `""` vs `0`) changes business logic | `Option<T>` for nullable fields; never default-initialize away meaningful nulls. |

## 6. Data Access Patterns (COM & .NET)

Inventory the exact data-access layer per variant—do not assume ADO.NET just because the project is `.vbproj`:

- **Classic COM libraries:** **ADO** (`ADODB.Connection`/`Recordset`), **DAO** (`DAO.Database`/`Recordset`, Jet-native), **RDO** (legacy ODBC remote objects), and **bound controls** (`ADODC`, `MSDataGrid`, `DataList`, `DataCombo` coupling UI widgets straight to cursors).
- **.NET transitional trap:** early VB.NET/C# WinForms ports frequently keep **`ADODB` COM interop** (`Interop.ADODB.dll`) instead of migrating to `SqlClient`, `OleDb`, or `Odbc`. Flag `CommandType.StoredProcedure` calls separately because parameters may hide business rules or designer artifacts.

| Data-access API | Typical marker | Risk / behavior to audit | Target mapping |
| --- | --- | --- | --- |
| **ADO** (COM) | `ADODB.Connection`, `ADODB.Recordset` | Cursor/lock modes, `.Find`, global `BeginTrans` | Parameterized repository + short txn |
| **DAO** (COM) | `DAO.Database`, `DAO.DBEngine` | Jet-specific queries, workspace security, bound `Data` control | SQLite/PG queries + typed structs |
| **RDO** (COM) | `RDO.rdoConnection`, `MSRDO20.DLL` | Legacy ODBC cursor library, synchronous blocking calls | Async `sqlx` or synchronous `rusqlite` on a worker |
| **Bound controls** | `MSADODC.OCX`, `DataGrid`, `DataList` | UI directly mutates live cursor; hidden SQL on refresh | Explicit load/save commands + UI grid |
| **ADODB interop** (.NET) | `Interop.ADODB`, `ADODB.RecordsetClass` | COM lifetime leaks on Windows; prevents cross-platform .NET | `Microsoft.Data.SqlClient` (in-place) or Rust driver |
| **`SqlClient` / `OleDb` / `Odbc`** | `System.Data.SqlClient`, `OleDbConnection` | Concatenated SQL, `DataAdapter.Fill` used for `INSERT`/`UPDATE` | Bound parameters + explicit non-query calls |

- **ADO Recordset semantics to record:**
  - `CursorType`: `adOpenForwardOnly`, `adOpenKeyset`, `adOpenDynamic`, `adOpenStatic`.
  - `LockType`: `adLockReadOnly`, `adLockPessimistic`, `adLockOptimistic`, `adLockBatchOptimistic`.
  - `CursorLocation`: `adUseServer` vs `adUseClient` (affects sorting, `.Find`, `.RecordCount`, and disconnect behavior).
  - Compare requested and actual cursor/lock settings after Open. ADO client cursors support only `adOpenStatic`.
  - Operations: `.Find` (single-column criterion with `#date#` support, sensitive to current position and direction, check EOF/BOF on misses), `.AddNew` / `.Update` / `.Delete`, and `.State` checks (`adStateOpen`).
- **Critical transaction and numbering antipatterns:**
  - **Global connection + global recordsets** held open for the entire session, combined with a **connection-scoped `BeginTrans` held across UI actions** committed/reopened on every save. Map this to Bucket 2: short, per-use-case transactions with scoped connections.
  - **Non-atomic multi-table writes** (e.g., save header, loop lines, update stock in a later pass via an `Updated` flag). Merge into one ACID transaction.
  - **Client-side "last + 1" numbering** (`SELECT MAX(id)+1` or reading the last record) fails under concurrent stations. Replace with DB `IDENTITY` / `SERIAL` / sequence or an atomic counter table inside the transaction.

## 7. MS Access (`.mdb` / `.accdb`) Extraction & Dialect

Stay read-only on original database files. Copy to a scratch directory if inspecting derived text.

### Tool check & fallback order
1. **`mdbtools`** (preferred on Linux/macOS): check `which mdb-tables mdb-schema mdb-export mdb-queries`. Run `mdb-tables -1 <file>` and `mdb-schema <file> postgres` (or `sqlite`).
2. **Python fallback:** `access_parser` (pure Python reader) when `mdbtools` is unavailable.
3. **Header & strings fallback** (when no parser is installed): check magic string (`Standard Jet DB` or `Standard ACE DB`) and format byte at **offset `0x14`**. This identifies a format family, not the application version that last saved the file:

| Byte at `0x14` | Format | Access version |
| --- | --- | --- |
| `0x00` | Jet 3 | Access 95/97 |
| `0x01` | Jet 4 | Access 2000 / 2002 / 2003 |
| `0x02` | ACE 12 | Access 2007 |
| `0x03` | ACE 14 | Access 2010 |
| `0x04` | ACE 15 | Access 2013 |
| `0x05` | ACE 16 | Access 2016 |
| `0x06` | ACE 16 | Access 2019 format |

Prefer `mdb-ver` when available. For sanitized fixtures only, inspect candidate object names privately with `strings` (Jet 3 code page) or `strings -e l` (UTF-16LE where present). Mark results partial. Never infer column types from strings or log raw output.

### Embedded Access objects & Jet SQL dialect
- **Embedded logic:** inspect `MSysObjects` (when readable) for **saved queries** (including `~sq_*` form/report record sources), **forms**, **reports**, **macros**, and **VBA modules**. Treat each embedded form/macro/query as application code, not just schema.
- **Jet SQL translation checks:**

| Jet SQL construct | Pitfall | Target SQL (SQLite / PostgreSQL) |
| --- | --- | --- |
| `#mm/dd/yyyy#` | US-ordered literal independent of locale | Bound typed date parameter (`DATE`) |
| `TOP n` | Includes boundary ties with `ORDER BY`. Unordered selection is arbitrary. | PG `FETCH FIRST n ROWS WITH TIES` or filter `RANK() <= n` on the same sort keys. Use `LIMIT n` only for unique ordering. |
| `IIF(cond, a, b)` | Evaluates both branches in VBA contexts | `CASE WHEN cond THEN a ELSE b END` |
| `DISTINCTROW` | Compares whole records from contributing tables. Ignored for one table or projections from every joined table. | Use `EXISTS` for existence joins. Projected `DISTINCT` can collapse distinct records. |
| Nested joins | Jet restricts INNER JOIN nesting inside outer joins | Preserve grouping and test unmatched rows |
| `a & b` vs `a + b` | VB6/VBA `&` treats one Null as empty, two as Null. String `+` propagates Null | Guard both-Null first, then `COALESCE(a,'') \|\| COALESCE(b,'')` vs `a \|\| b` |
| `Nz(expr, fallback)` | Access-only null coalescing | `COALESCE(expr, fallback)` |
| `First(col)` / `Last(col)` | Unordered page-dependent aggregates | Explicit `ORDER BY` + window function / `LIMIT 1` |

- **Security:** check for database passwords and workgroup security (`.mdw`) files; never commit or echo passwords.
- **Schema drift:** compare Access table/column names against SQL Server and MySQL copies in the same repo. Legacy `.mdb` files are often earlier prototypes with incompatible schemas.

## 8. SQL Server / T-SQL Scripts & Backups

### Script encoding & `.bak` inspection
- **UTF-16LE scripts:** SSMS/Enterprise Manager often exports `.sql` in UTF-16LE. Check with `file <script.sql>` (`Unicode text, UTF-16, little-endian`). Convert to a **derived copy outside the checkout** with `iconv -f UTF-16LE -t UTF-8 <src> > <derived>` before `rg`/`nl -ba` inspection; cite line numbers carefully against the canonical file or note the derived file.
- **`.bak` backups:** treat extensions and `file` output as clues. An NTBACKUP/MTF signature alone cannot distinguish a native SQL Server backup from a wrapped archive. Use `RESTORE HEADERONLY` only on an authorized, isolated, compatible SQL Server instance. It exposes backup metadata only. Without an authoritative schema export or separately approved isolated restore of sanitized data, mark schema drift unknown.

### T-SQL to target type mapping

| SQL Server / T-SQL | Notes | Target (SQLite / PostgreSQL) |
| --- | --- | --- |
| `money`, `smallmoney` | Fixed 4-decimal currency (`smallmoney` = 4 B, `money` = 8 B) | PG `numeric(19,4)` / SQLite integers scaled by 10,000 or exact decimal text (`rust_decimal`) |
| `real`, `float` | IEEE-754 binary floating-point; often misused for money/weights | `double precision` for physics/metrics; **exact decimal** if money-like |
| `decimal(p,0)` / `numeric(p,0)` | Often used as surrogate IDs or whole-amount counters | `BIGINT`/`numeric(p,0)` (verify signed 64-bit range before using BIGINT) |
| `datetime` | 3.33 ms tick rounding; range 1753–9999 | `timestamp` (UTC/naive per domain) — note rounding drift vs `datetime2` |
| `datetime2`, `smalldatetime` | `datetime2(p)` has 0–7 fractional digits, `smalldatetime` rounds to minutes. Neither stores a zone. | Preserve wall time unless the zone is known. Test loss of the seventh digit in PG timestamps or retain exact text. |
| `uniqueidentifier` | 16-byte GUID (mixed-endian byte order in binary exports) | `uuid` (PG) / canonical lowercase UUID string (SQLite) |
| `nvarchar`, `nchar` | UCS-2 or UTF-16 by collation. Length counts byte-pairs. `nchar` pads with spaces | UTF-8 `text` / `varchar`; trim policy explicit |
| `char` vs `varchar` | `char(n)` pads trailing spaces; most comparisons pad the shorter operand. Test trailing spaces in `LIKE` patterns separately | `varchar`/`text` with explicit trim/normalization |
| `bit` | 0/1/NULL (never a string `"true"`) | `boolean` (PG) / `0`/`1` integer (SQLite) |
| `image`, `text`, `ntext` | Deprecated LOB types | `bytea`/`BLOB` (`image`), `text` (`text`/`ntext`) |
| `IDENTITY(seed,inc)` | Generated values can have gaps. Uniqueness needs a separate constraint. | Preserve seed, increment and next value in PG. SQLite `INTEGER PRIMARY KEY` requires compatible key and reuse semantics. |

### Dialect, constraints & drift checks
- **Collations:** SQL Server defaults such as `*_CI_AS` are **case-insensitive** (affecting usernames, codes, PK lookups, and `WHERE` clauses). Check actual column collations and test case, accents and uniqueness. PG `citext` and SQLite built-in `NOCASE` (ASCII only) may differ.
- **Batch & programmable objects:** handle `GO` batch separators (client directive, not SQL), designer-generated CRUD **stored procedures**, **triggers**, named defaults (`DF_*`), and `PK_*`/`FK_*` constraints.
- **Two-way drift audit (mandatory):**
  1. **Script vs backup:** compare indexes, PK/FK constraints and column properties such as `IDENTITY` separately against verified schema evidence.
  2. **Code vs schema:** recordset field names (`rs!FieldName`), inline SQL, and stored procedure calls often reference columns renamed or missing in `.sql` exports. Reconcile divergent schemas across Access/SQL Server/MySQL copies before drafting target DDL.

## 9. Crystal Reports & Legacy Reporting

- Inventory every `.rpt` (check for OLE compound format), `crystl32.ocx` / `Crystal.CrystalReport` control, and `CrystalDecisions.*` .NET assembly reference.
- Capture `ReportFileName`, redacted `Connect` metadata, `SelectionFormula` (injection surface), parameter prompts, and subreports.
- Flag **missing `.rpt` files** referenced in code and **absolute developer drive paths** (e.g., `D:\Projects\...`).
- Classify reporting as **Bucket 3 (gap without equivalent)** and offer three exits for user approval:
  1. Rebuild as templated **PDF/HTML reports** from typed Rust/SQL queries.
  2. **Coexist** with Crystal Reports (Windows host/runner) during phased rollout.
  3. **Retire** unused or orphaned reports whose `.rpt` files are missing.

## 10. COM, OCX, Win32 API & Windows Registry

- Inventory every third-party `.ocx`/`.dll` (skin engines, registration/licensing controls, custom grids, chart controls) with GUID, version, and license status.
- Flag `.bat` `Regsvr32` installation scripts and **bundled `REGSVR32.EXE`** or runtime installers (Bucket 4: replaced by target installer).
- Audit every `Declare Function/Sub` Win32 API call: note **ANSI** (`Alias "...A"`) vs Unicode (`...W`), buffer sizing, `ByRef` output params, and VB6/VBA `Long` (32-bit) vs VB.NET `Long` (64-bit) and pointer-width types (VBA7 `LongPtr`, .NET `IntPtr`) for portability.
- Inventory **Windows Registry** reads/writes (`GetSetting`/`SaveSetting`, `advapi32`, `HKCU`/`HKLM`), including connection settings, printer choices, and trial/licensing flags.

## 11. Legacy VB Security Checklist

Feed every finding into Etapa 0 (`00-cartografia`) and `migration-security-review`:

- [ ] **Hardcoded DB credentials:** scan `Provider=`, `DSN=`, `uid=`, `pwd=`, `User Id=`, `Password=`, `sa` in `.bas`/`.vb`/`.frm`/`.config`.
- [ ] **Reversible password obfuscation:** character shifts, Base64, or XOR with fixed keys. Plan forced reset and Argon2id; never ship plaintext comparison.
- [ ] **SQL injection:** string concatenation in `Connection.Execute`, `CommandText`, `SqlCommand`, or `DataAdapter`.
- [ ] **`Recordset.Find` criteria injection:** user input concatenated into `.Find "..."` strings.
- [ ] **Crystal `SelectionFormula` injection:** user input concatenated into report filter formulas.
- [ ] **UI-only authorization:** menu enable/disable checks against hardcoded usernames (e.g., username equals `"admin"`) instead of server/core role enforcement.
- [ ] **Registry/trial licensing:** client-side expiry flags or XOR-encoded trial counters.
- [ ] **Sample databases with real-looking credentials:** redact usernames, passwords, emails, and PII found in `.mdb`/`.MYD`/`.bak` sample data—**never copy secrets into plans, logs, or tests**.
- [ ] **Bundled executables in repo:** flag `.exe`/`.dll`/`.ocx` binaries; **never execute them during planning**.

## 12. Desktop Baseline for 32-bit VB6 Apps

Extending [desktop_migration.md](desktop_migration.md): use a trusted build and synthetic data on Windows.
- Measuring cold start, idle/peak RSS, and save latency requires an **isolated Windows VM** with the VB6 runtime, registered OCXs, and, where used, matching 32-bit ODBC drivers (plus installer size from packaging artifacts).
- If no authorized Windows VM is available during planning, record each metric as `unknown — measure on isolated Windows VM with VB6 runtime, OCX, and 32-bit ODBC DSN` and **block `full_rewrite`** under Rule 2.

## 13. G3 Manual Edge Cases (Uncovered Before Cutover)

Include applicable rows in the plan's **Uncovered Edge Cases — Manual Testing Before Cutover** table:

- **Mixed date formats & locale:** `dd/mm/yyyy` vs `mm/dd/yyyy` vs `yyyy/mm/dd` across client OS locale, Jet `#date#`, and SQL Server `SET DATEFORMAT`.
- **Money / `real` rounding:** compare totals, tax, and line-item rounding (banker's rounding vs half-up) against exact decimal output.
- **Mid-flow crash under global transaction:** power loss/kill midway through a multi-table save must leave zero partial headers or miscounted stock.
- **Silent `On Error Resume Next` failures:** verify write/commit errors surface visibly instead of reporting success.
- **`MAX+1` numbering races:** two stations saving concurrently must produce distinct document numbers without collision.
- **Mixed flag types:** legacy `char`/`varchar` (`'Y'`, `'0'`, `' '`) vs numeric/bit flags in `WHERE` and login-expiry checks.
- **ANSI / cp1252 → UTF-8:** accented names, currency symbols, and `nvarchar` strings round-trip without mojibake.
- **Report parity:** PDF/HTML replacements match totals, groupings, page breaks, and filters of active `.rpt` files (missing files stay unresolved until disposition is approved).

## 14. JSONL Hints (`stage: "00-cartografia"`)

Emit one record per finding using the six canonical fields (`stage`, `file`, `line`, `error_type`, `status`, `detail`):

```jsonl
{"stage":"00-cartografia","file":"app/Project.vbp","line":49,"error_type":"none","status":"pass","detail":"VB6 desktop detected, Startup=Sub Main; routed to vb_microsoft_db_migration.md + desktop_migration.md"}
{"stage":"00-cartografia","file":"data/legacy.mdb","line":null,"error_type":"missing_tool","status":"skipped","detail":"mdbtools/access_parser absent; format byte at offset 0x14 verified; table names partial via strings -e l"}
{"stage":"00-cartografia","file":"db/schema.sql","line":1,"error_type":"encoding_utf16","status":"manual","detail":"T-SQL export is UTF-16LE; inspected via iconv derived copy outside checkout; check PK/FK drift vs backup"}
{"stage":"00-cartografia","file":"src/modMain.bas","line":27,"error_type":"shared_transaction","status":"manual","detail":"session-wide BeginTrans committed on save; Bucket 2 redesign to per-use-case transactions"}
{"stage":"00-cartografia","file":"src/frmLogin.frm","line":151,"error_type":"sql_injection","status":"manual","detail":"concatenated SQL in login lookup; check hardcoded credentials and reversible password obfuscation"}
{"stage":"00-cartografia","file":null,"line":null,"error_type":"missing_metric","status":"skipped","detail":"32-bit VB6 desktop baseline unknown — measure on isolated Windows VM before recommending full_rewrite"}
{"stage":"00-cartografia","file":null,"line":null,"error_type":"none","status":"pass","detail":"summary: N variants detected, 1 reference variant, schema drift and legacy security findings logged"}
```

## 15. Enterprise VB6 + SQL Server Estates (Large Multi-Project Codebases)

Apply these checks **in addition to** §4–§13 when Etapa 0 finds a large enterprise estate: dozens or hundreds of `.vbp`/`.vbg` files, COM DLL/OCX projects, thousands of stored procedures, or mixed VB6 + VB.NET trees. They come from read-only empirical validation on large enterprise VB6 + SQL Server codebases, and generalize to any VB6/VB.NET + SQL Server / Access / COM migration. Stay read-only: inspect derived UTF-8 copies outside the checkout, never register, build, or execute anything from the repo, and never copy secret values into plans, logs, or tests.

| # | Enterprise gap | Etapa 0 check (static, read-only) | Planning consequence |
| --- | --- | --- | --- |
| E1 | **Multi-COM project graph** (`.vbg` groups, many `.vbp`, binary references) | Inventory every `.vbg` (including `StartupProject=`) and `.vbp` grouped by `Type=` (`Exe`, `OleDll`, `OleExe`, `Control`). Resolve each `Reference=`/`Object=` binary path (e.g., `..\DLL - OCX - EXE\*.dll`) to the producing project via `ExeName32=` or the project/binary name. Collapse duplicate copies (`_dbg`, `Backup`, `bak`, old-version folders, scratch folders) so the component count is distinct output binaries, not `.vbp` files. List binary references with no local source, and build the component dependency graph (edges, cross-folder edges, cycles) to order waves. | Components, not folders, define migration units; unresolved binary-only dependencies are Bucket 3 until disposition is approved. |
| E2 | **Late-bound COM activation by variable ProgID** | Find `CreateObject(...)` / `GetObject(...)` (and wrappers around them) whose argument is not a string literal, plus `CallByName`. Map variable values to candidate ProgIDs from assignment sites, configuration tables, or plugin/document registries. | Hidden dependencies never appear in `Reference=`; record them as a hidden seam and inventory them before any cut. |
| E3 | **In-house COM interface frameworks** (`Implements`) | Count `Implements` lines, list the interface type libraries they target (ABM/CRUD, menu, document, plugin contracts), and map which business classes implement which interfaces. | Interface contracts are usually clean module boundaries; map them to traits/interfaces in the target and treat the implementing classes as plugin modules. |
| E4 | **Large stored-procedure estates with logic split VB <-> SP** | Count `CREATE PROC`/`CREATE PROCEDURE` statements, distinct names, names defined more than once, and names belonging to vendor scripts (E10). Inventory `DECLARE ... CURSOR`, `#temp` tables, dynamic SQL (`EXEC(@sql)`, `EXEC('...')`, `sp_executesql`), `GOTO`, `RAISERROR`/`THROW`, and `xp_` usage. Build the **VB <-> SP call map** from string literals (`"sp_..."`, `"exec ..."`, `"dbo...."`) in VB, including literals concatenated with `&` to build parameters. Trace transactions that start in VB (`BeginTrans`) and continue inside SPs, or vice versa. | Logic split across VB and SPs with text-built parameters and cross-boundary transactions is an entangled seam: migrate per use case, replace concatenation with bound parameters, and decide set-based vs application-side rewrites per SP. |
| E5 | **Incomplete DDL** (missing permanent `CREATE TABLE`) | Count permanent `CREATE TABLE` names separately from `#temp`/`##temp` tables, table variables, and vendor scripts. Compare them with tables referenced by SPs, views, triggers, VB SQL literals, and report datasources. Any referenced core table without DDL means the schema is incomplete. | Request an authorized, read-only schema extraction from a live or restored database (catalog views or a schema-only script) on an isolated instance; never infer columns or types from query text. Until then, mark schema completeness `unknown`. |
| E6 | **Multi-company / tenant scoping columns** | Detect a tenant or company key column (e.g., `emp_id`, `company_id`, `tenant_id`) repeated across many SPs, views, and VB filters; check whether the master table for that key has DDL (see E5) and whether every query filters on it. | Record it as a cross-cutting isolation rule. In the target, enforce it centrally (mandatory repository filter, PostgreSQL row-level security, or equivalent) and add parity tests for cross-tenant leakage. |
| E7 | **Win32 `Declare` APIs at scale** | Inventory `Declare Function/Sub` by target library (`user32`, `gdi32`, `gdiplus`, `kernel32`, `advapi32`, `comctl32`, `winspool`, `wsock32`/`ws2_32`, `shell32`) and by owning project; count non-`PtrSafe` (32-bit) declarations, `Alias "...A"` ANSI variants, callbacks (`AddressOf`), and window subclassing. | Concentrations in custom controls, printing, charting, and sockets are Bucket 3 platform gaps (reimplement, wrap, or retire, with user decision); they are not portable line-by-line. |
| E8 | **In-house OCX / UserControl toolkits** | Inventory `Type=Control` projects, `.ctl`/`.ctx` files, and `Object=` references to in-house `.ocx` files separately from Microsoft/third-party controls; map each control to the forms that host it. | Rebuild as target UI components (design system for the Tauri v2 + Vite+ (`vp`) with Bun frontend); visible behavior changes are proposals. |
| E9 | **Proprietary report engines** (non-Crystal) | Inventory in-house report definitions (often XML files with custom extensions) separately from `.rpt`. Extract each report's datasource (SP or query), parameters, groupings, and embedded connection strings (`StrConnect`, `User ID=`, `PWD=`), redacting values. | Classify as Bucket 3; rebuild as templated PDF/HTML reports fed by typed queries, and carry the datasource SPs into the VB <-> SP call map (E4). |
| E10 | **Repository noise and non-application artifacts** | Separate vendor system scripts (e.g., Microsoft `instcat.sql` catalog procedures and tables) from application SPs and tables. Separate unrelated database dumps (e.g., MySQL dumps from bundled websites or CMS installs) from the application schema. List committed binaries (`.dll`, `.exe`, `.pdb`, `.msi`, `.ocx`), generated folders, and duplicate copies. | Exclude noise from LOC, SP, and table counts, and list it under "What NOT to port" (Bucket 4) for confirmation. |
| E11 | **Mixed source encodings** | Check encodings per extension with `file`: VB6 `.frm`/`.cls`/`.bas`/`.ctl` are often Windows-1252/Latin-1 (cp1252), some files UTF-8, and `.sql` exports often UTF-16LE; detect embedded NUL bytes, which make `rg`/`grep` treat a file as binary. Normalize to derived UTF-8 copies outside the checkout and use `--text`/`-a` only when needed, preserving line numbers. | Encoding mistakes corrupt accented identifiers, captions, and string literals, and silently drop files from counts; record the encoding per file group in the inventory. |
| E12 | **Windows services and Office/server automation** | Inventory service projects and references (NT Service API, service installers), custom TCP/IP or socket modules, SQL-DMO/SMO administration (backups, jobs), and Office automation (`Excel.Application`, `Word.Application`). | Bucket 3 gaps: decide per integration between a target service/worker, a library replacement, or retirement, with user approval. |

### Enterprise security red flags

Add these to the §11 checklist for enterprise estates (record location and type only; never copy secret values):

- [ ] **Privileged `sa` or shared SQL logins in connection strings**, including report definitions and installer/seed scripts.
- [ ] **Seeded default users with empty or default passwords** in installation/initialization SQL.
- [ ] **Certificates and private keys committed to the repo** (e.g., `.p12`, `.pfx`, `.pem`, `.key`, raw private-key files used for tax/e-invoicing or signing). Treat them as compromised: recommend rotation and removal from version control after approval.
- [ ] **Stored-procedure calls and dynamic SQL built by string concatenation** in VB or T-SQL (`EXEC(@sql)` without `sp_executesql` parameters).

### Target guidance for enterprise estates

- Default target stays a **modular monolith**: Rust core (domain, use cases, typed repositories with bound parameters) behind an API, with a **Tauri v2** desktop shell whose frontend is built with **Vite+ (`vp`) with Bun** (never plain Vite or npm).
- Mandatory counter-proposal for SP-heavy estates: keep a supported SQL Server version and the application stored procedures as the data layer, and replace only the VB6/COM client with Tauri v2 + Rust calling the same SPs with typed parameters. Lower accounting risk, but it retains cursors, dynamic SQL, and T-SQL coupling.
- Suggested wave order: schema extraction and inventory -> kernel, data access, and security -> master data -> transactional domains -> reporting -> external integrations (e-invoicing, services, Office automation).
