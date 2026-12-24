# Changelog

## [2.4.0]

### Security

#### High
- **sql/select.py**: `Select.limit()` now converts `limit` and `offset` to integers. A string `offset` passed through `DbGrid.run()`, `Repository.list()` or `Select.limit()` was previously written into the SQL text unchanged. A non-numeric string now raises `ValueError`, and a negative offset raises `SqlError` (#20).

#### Medium
- **sql/dialect.py, sql/common.py**: JSON paths on MySQL and ClickHouse, and in a `JsonField` whose dialect has no JSON support (or is not set), now escape backslashes, which both servers treat as an escape character inside string literals. A custom dialect for a server where backslash is an ordinary character can set `literal_backslash = True`. Callers that doubled backslashes in JSON paths themselves must stop doing so. With the MySQL `NO_BACKSLASH_ESCAPES` mode, a backslash in a path now reaches the server doubled (#21, #31).
- **sql/dialect.py**: ClickHouse identifiers now escape backslashes. Previously a name containing `\"` could close the identifier early, e.g. making `drop_table()` drop another table (#22).
- **sql/dialect.py**: JSON paths that start with a quote are no longer passed to the SQL text unescaped. Paths that are already quoted (`'$.name'`) still work, unless they contain backslash escapes such as `\'`; pass those unquoted. To pass a SQL expression as the path, wrap it in `Literal` (#23).

### Fixed
- **repository.py, backend/clickhouse/repository.py**: `fetch_pk()`, `valid_pk()` and `delete_pk()` now raise `RepositoryError` when the key is `None`, and the cached SQL no longer depends on the key value. Previously a `None` key cached malformed SQL and broke later calls on the same repository instance (#24).
- **sql/dialect.py**: `has_path()` / `json_contains_path()` on PostgreSQL now uses the `?` operator and strips a `$.` prefix. Previously it rendered `??`, which PostgreSQL rejects. It checks one top-level key. Fields marked as `json` are cast to `jsonb` for `has_path()` and `contains()` (#29).
- **sql/common.py, sql/dialect.py**: Chained `JsonField` access (`jf["a"]["b"]`) and further calls on an indexed field now generate valid SQL. The `::jsonb` / `::json` cast of an indexed `PgJsonField` applies to the whole expression, and with a dialect the column name is quoted: `("data"->'a')::jsonb` (#30).
- **sql/dialect.py**: Added `ClickHouseSqlDialect.json_extract_object()`, which returns raw JSON with `JSONExtractRaw`. `PgJsonField.extract_object()` with a ClickHouse dialect now uses it instead of `JSONExtractString` (#30).
- **sql/common.py, sql/dialect.py**: On MySQL, `jf[key]` accepts plain keys and integer indexes as well as JSON paths: `jf["a"]` gives the path `$.a`, `jf["first-name"]` gives `$."first-name"` and `jf[0]` gives `$[0]`. `JsonField` does the same without a dialect, where `jf["$.a"]` gave `$.$.a`; an integer there is now an array index and no longer an object key. With a PostgreSQL dialect, `jf["0"]` is now the key `"0"` and no longer an array index; use `jf[0]` for that.
- **sql/dialect.py**: On ClickHouse, `has_path()` / `json_contains_path()` accepts a plain key (`has_path("b")`) as well as a path. Previously ClickHouse rejected the plain key.
- **sql/dialect.py**: On PostgreSQL and ClickHouse, only quotes that enclose the whole JSON key are removed. Previously a key such as `dogs'` lost its last character.
- **repository.py, sql/select.py**: `Repository.list()` and `DbGrid.run()` now apply `offset` when there is no `limit`; it was silently ignored. A negative or non-numeric `offset` without a limit therefore raises an error now. `Select.limit(None, offset)` is now valid (#34).
- **sql/select.py**: An unlimited query (`Select.limit(-1)`) now renders valid SQL on SQLite, MySQL and ClickHouse, which reject `LIMIT ALL`. A custom dialect can set `limit_all`.
- **sql/select.py**: `Select.order()` with a dict of several fields no longer generates invalid SQL.
- **cli/manage.py**: The `rickdb` command starts without `psycopg2` installed. Since 2.3.0 it failed on installations without a PostgreSQL extra.
- **docs**: `where_or()` was described as joining the conditions inside the group with `OR`. It joins the group to the preceding condition; use `orwhere()` inside the group. Queries written from the old example return different rows than intended.
- **docs**: `Update.table(record)` was described as adding a WHERE clause on the primary key. It does not, and without `where()` it updates every row; `Repository.update()` is not affected.

### Dependencies
- **setup.cfg**: The minimum versions are now `setuptools` 84.2.1, and `psycopg2` / `psycopg2-binary` 2.9.13 for the `pgsql` and `pgsql-binary` extras. Development dependencies were updated as well; where the latest release no longer supports Python 3.10, that version keeps the last compatible one.
- Tests and examples now use PostgreSQL 19 and ClickHouse 26.12.

### CI
- **sbom.yml**: Syft and Grype are installed from pinned releases with checksum verification. Scanning runs without write permissions, and signing and upload moved to a separate job. The Dependency-Track key is only exposed to its upload step (#25).
- **publish.yml**: Build and publish are separate jobs, and all actions are pinned to commit SHAs. Publishing uses the `pypi` environment, and switches to Trusted Publishing once the `PYPI_API_TOKEN` secret is deleted (#26).
- **ci.yml**: Actions are pinned to commit SHAs. Added a monthly Dependabot configuration for GitHub Actions (#32).
- Updated `actions/checkout` to v7, `actions/setup-python` to v7 and `sigstore/cosign-installer` to v4, which installs Cosign 3. Release SBOMs are now signed as `*.sigstore.json` bundles instead of `*.sig` files; use `cosign verify-blob --bundle` to verify them.

### Examples
- **docker-compose.yml**: The example databases listen on `127.0.0.1` only, and ClickHouse access management is no longer enabled (#27).

## [2.3.0]

### Added
- **Keyset pagination**: Added repository-backed `Keyset` and `Repository.seek()` for forward-only cursor pagination using parameterized SQL row-value comparison. `Keyset.run()` accepts a per-call `qry=` base query, while `default_query()` can be overridden for reusable filtered or joined queries. Keyset fields must be selected, non-null, and collectively unique; all fields share one sort direction.
- **Query builder**: Added `Select.where_row()` for parameterized row-value comparisons and `Select.has_order()` / `Select.has_limit()` for pagination-query validation.

### Testing
- **Keyset integration**: Added dedicated full-walk coverage for SQLite, PostgreSQL connections, PostgreSQL pools, and ClickHouse. The suite covers tied composite keys, ascending and descending traversal, explicit base queries, and overridden cached base queries.

## [2.2.5]

### Changed
- **Packaging**: The PostgreSQL driver is now an optional dependency exposed via extras instead of a hard `install_requires` pin. Install with `rick-db[pgsql]` (builds `psycopg2` from source) or `rick-db[pgsql-binary]` (prebuilt `psycopg2-binary` wheel) — both satisfy the `psycopg2` import. Dev tooling bumped: `pytest` 9.1.1, `coverage` 7.14.3, `tox` 4.56.1, `clickhouse-connect` >=1.3.0.

## [2.2.4]

### Changed
- **Testing**: Replaced the `tox-docker` setup with [testcontainers](https://testcontainers.com/). The PostgreSQL and ClickHouse containers used by the integration tests are now started and stopped from `tests/conftest.py` (session-scoped fixtures), so the suite can be run with a plain `pytest` invocation and no longer depends on `tox` or environment-variable wiring. Removed the `[docker:*]` sections from `tox.ini` and swapped `tox-docker` for `testcontainers[postgres]` in `requirements-dev.txt`.

### CI
- Added a `CI` GitHub Actions workflow (test matrix on Python 3.10–3.14, flake8/black lint, build, `pip-audit` + `bandit` security scan, gated by a `ci-success` job), replacing `run-tests.yml`.
- Reworked the SBOM workflow to generate CycloneDX + SPDX SBOMs, scan them with Grype, sign them with Cosign, and upload them to the release (with optional Dependency-Track submission).

## [2.2.3]

### Security

#### Medium
- **sql/dialect.py, sql/common.py**: Fixed SQL injection in JSON path handling. The `path` argument of `json_extract()`, `json_extract_text()`, `json_contains_path()`, `json_path_query()` and the corresponding `JsonField`/`PgJsonField` helpers was interpolated into the generated SQL wrapped in single quotes without escaping embedded quotes. A JSON path sourced from untrusted input could break out of the string literal and inject arbitrary SQL. Embedded single quotes are now escaped (doubled) via a new `SqlDialect._quote_str()` helper across all dialects (PostgreSQL, MySQL, ClickHouse, SQLite, default). Note: JSON paths are still interpolated, not parameterized — callers should continue to treat them as code, not data.

#### Low
- **sql/common.py**: `PgJsonField.__getitem__` (square-bracket key access) now emits a single-quoted, quote-escaped JSON key (`data->'name'`) instead of a double-quoted one (`data->"name"`). The previous form was parsed by PostgreSQL as an identifier reference rather than a JSON key (a correctness bug) and did not escape the key.
- **cli/commands/dto.py**: The `dto` code generator interpolated database-derived table, schema, and column names into single-quoted Python string literals without escaping. A maliciously named database object could inject code into the generated DTO module. Identifier string values are now emitted via `repr()`, and attribute names are validated as Python identifiers (raising an error otherwise) before being written.

### Changed
- Dependencies bumped to latest releases: `psycopg2`/`psycopg2-binary` 2.9.12, `toml` 0.10.2, `setuptools` 82.0.1, `clickhouse-connect` >=1.1.1, and dev tooling (`pytest` 9.0.3, `pytest-cov` 7.1.0, `coverage` 7.14.1, `tox` 4.55.0, `mkdocs-material` 9.7.6, `mdx-include` 1.4.2).

### Documentation
- **docs/json_operations.md**: Added a security warning clarifying that JSON paths are interpolated (not parameterized) and must not be built from untrusted input, and corrected the no-dialect `JsonField['name']` example output.
- **docs/classes/pgjsonfield.md, docs/json_operations.md**: Updated `PgJsonField` `->` examples to use single-quoted JSON keys (`data->'name'`) to match the corrected operator output.

## [2.2.2]

### Added
- `ClickHouseConnectionPool` — thread-safe connection pool for ClickHouse, with configurable `minconn`/`maxconn`, connection health checks via `ping`, stale connection recovery, custom connection factory support, and profiler passthrough
- `ClickHouseManager` now accepts both `ClickHouseConnection` and `ClickHouseConnectionPool`, with optional `database` parameter override
- Integration and concurrency tests for `ClickHouseConnectionPool`
- Pool-based `ClickHouseManager` integration tests

### Performance
- Cache SQL identifier quoting (`_qi()`) with `@lru_cache` across all dialects, eliminating redundant string work on repeated field/table references
- Replace `.format()` string building with f-strings throughout query builders (`select.py`, `insert.py`, `update.py`, `delete.py`, `dialect.py`, `common.py`)
- Replace `list(dict.items()).pop()` anti-pattern with `next(iter(dict.items()))` in `Select._where()`, `having()`, `_join()`, `_parse_table_def()`
- Remove unnecessary `.keys()` calls from dict membership tests in `Select` and `BaseRecord`
- Single-pass `_render_from()` replaces three separate classification loops plus three rendering loops
- Use `isinstance()` instead of `type() in [list, tuple]` checks in `Select`
- Cache `Fn.count()` singleton for the common no-arg `COUNT(*)` case
- Optimize `BaseRecord.asrecord()` to use dict comprehension instead of copy-and-pop loop
- Simplify `BaseRecord.__getattribute__()` to use `dict.get()` instead of `in .keys()` + lookup
- Replace `_valid_joins`/`_valid_unions`/`_valid_order` lists with `frozenset` for O(1) membership checks
- Remove redundant `.strip()` from `Select.assemble()` by filtering empty parts and fixing root cause in `_render_order()`
- Use `.extend()` instead of per-element `.append()` loops for value list copying

### Changed
- Fixed ClickHouse docker image tag in `tox.ini` from non-existent `25.8` to `25.6`
- **Breaking:** ClickHouse migrations no longer support multiple SQL statements per file. The previous semicolon-based splitting was unreliable (broke on semicolons inside string literals). Each migration file must now contain a single SQL statement.

### Bug Fixes

#### Critical
- **profiler/profilers.py**: `NullProfiler.get_events()` now returns an empty `EventCollection` instead of `None`, preventing `TypeError` when iterating over profiler events on unprofiled connections
- **migrations.py**: `BaseMigrationManager.repository` property now caches the repository instance instead of creating a new one on every access, eliminating redundant object creation and enabling query cache reuse
- **sqlite/migrations.py**: Replaced naive `content.split(";")` with a string-aware statement splitter that respects single-quoted strings, preventing breakage on SQL containing semicolons in string literals

#### High
- **connection.py**: Replaced mutable default argument `profiler=NullProfiler()` with `None` sentinel pattern to avoid sharing a single profiler instance across all connections
- **repository.py**: Fixed `type() not in [list, tuple]` checks to use `isinstance()` in `update_where()` and `count_where()` for proper subclass support
- **repository.py**: Removed redundant `.keys()` call from `self.pk in data.keys()` in `update()`
- **mapper.py**: `BaseRecord.add()` now copies `_fieldmap` on first write to avoid mutating the class-level dict shared across all instances
- **profiler/profilers.py**: `DefaultProfiler` is now thread-safe — `add_event()`, `clear()`, and `get_events()` are protected by a lock; `get_events()` returns a snapshot copy

#### Medium
- **cache.py**: Removed redundant `.keys()` calls in `QueryCache.get()` and `has()`
- **dbgrid.py**: Removed redundant `.keys()` call in search type validation
- **insert.py**: `Insert.values()` now stores `list(values.keys())` instead of a `dict_keys` view that could change if the source dict is mutated
- **cli/config.py**: `type(config[k]) is dict` replaced with `isinstance()` for compatibility with dict subclasses from TOML parsers
- **cli/config.py**: Password file reader now strips trailing newline/carriage return to prevent authentication failures
- **cli/manage.py**: Replaced `p.name.rsplit(".py")[0]` with `p.stem` to correctly extract module names from filenames containing `.py` elsewhere
- **select.py**: Removed redundant `operator is not None` check inside the `else` branch of `_where()` where `operator` is guaranteed non-None
- **select.py**: Changed `str(cols) == "*"` wildcard check to `cols == "*"` to avoid false negatives when `cols` is a list

#### Low
- **mapper.py**: `type(data) is not dict` replaced with `not isinstance(data, dict)` in `__setattr__` for proper dict subclass handling
- **sql/common.py**: `JsonField.__getitem__` now uses dialect-aware JSON extraction instead of hardcoded PostgreSQL `->>`  operator; falls back to `JSON_EXTRACT()` without a dialect
- **cli/commands/dto.py**: Generated class names are now sanitized — non-alphanumeric characters are stripped and names starting with digits are prefixed with `T`
- **pool.py**: Fixed race condition in stale connection recovery where releasing the `_used` slot before creating the replacement could allow another thread to exceed `maxconn`
- **clickhouse/repository.py**: Fixed `type() not in [list, tuple]` checks to use `isinstance()`; removed redundant `.keys()` call
- **clickhouse_example.py**: Fixed `f.field_type` reference to `f.type` (attribute does not exist on `FieldRecord`)

## [2.2.1]

### Added
- `Fn` helper class for common SQL functions in the query builder, returning `Literal` instances for use in column definitions
  - Aggregate: `count`, `sum`, `avg`, `min`, `max`
  - Math: `abs`, `ceil`, `floor`, `round`, `power`, `sqrt`, `mod`, `sign`, `trunc`
  - General: `coalesce`, `cast`
- `WHERE IN` / `WHERE NOT IN` support for `Select`, `Update`, and `Delete` query builders with parameterized list/tuple values
- `cls` parameter on `Repository.fetch_one()`, `fetch_by_field()`, `fetch_where()`, `fetch_all()`, and `fetch_all_ordered()` to override the default record class
- Dataclass and plain class support in `Cursor.fetchone()`, `fetchall()`, and `exec()` — classes without `fromrecord` are instantiated via `cls(**dict(row))`

## [2.2.0]

### Added
- ClickHouse backend support via `clickhouse-connect` HTTP client
  - `ClickHouseConnection` — connection wrapper with DB-API 2.0 compatible cursor and client wrappers
  - `ClickHouseRepository` — repository with ClickHouse mutation syntax (`ALTER TABLE ... UPDATE/DELETE`)
  - `ClickHouseManager` — database introspection using `system.*` tables
  - `ClickHouseMigrationManager` — forward-only migration manager for ClickHouse
  - `ClickHouseUpdate` / `ClickHouseDelete` — SQL builders generating ClickHouse mutation syntax
  - `ClickHouseSqlDialect` — dialect with ClickHouse-specific placeholders, JSON functions, and no `INSERT...RETURNING`
- ClickHouse integration tests using `tox-docker` with `clickhouse/clickhouse-server:25.8`
- `clickhouse-connect>=0.7.0` added to dev dependencies
- `MySqlSqlDialect` — MySQL SQL dialect for the query builder, with backtick identifier quoting, `%s` placeholders, JSON support (`JSON_EXTRACT`, `JSON_UNQUOTE`, `JSON_CONTAINS`, `JSON_CONTAINS_PATH`), no `INSERT...RETURNING`, no `ILIKE` (uses `UPPER()` fallback in DbGrid)
- `json_exclude` parameter on `@fieldmapper` decorator to exclude fields from `asdict()` serialization at the class level
- `exclude` parameter on `asdict()` for per-call field exclusion, merged with class-level defaults
- Excluded fields remain accessible via attribute access, `asrecord()`, `fields()`, and `values()`

### Changed
- Updated `tox.ini` to include ClickHouse docker service alongside PostgreSQL

### Security
- **sql/dialect.py**: Fixed SQL identifier quoting across all dialects (PostgreSQL, SQLite, ClickHouse) to escape embedded double-quotes by doubling them (SQL standard). Previously, `dialect.table()`, `dialect.field()`, and `dialect.database()` wrapped names in double-quotes without escaping, allowing identifier injection in Manager DDL methods (`create_database`, `drop_database`, `drop_table`, `drop_view`)

## [2.1.0]

### Added
- Nested transaction support via savepoints in `Repository.transaction()` context manager; inner transaction failures automatically doom the outer transaction
- Python 3.12, 3.13, and 3.14 support in classifiers, CI matrix, and tox environments
- `Repository.transaction()`, `begin()`, `commit()`, `rollback()` documented in repository docs

### Changed
- Dropped Python 3.9 support (`pytest` 9.x requires Python >=3.10)
- Bumped `psycopg2` dependency from `>=2.9.2` to `>=2.9.11` (required for Python 3.13+ support)
- Removed Python 3.8 classifier (already unsupported via `python_requires = >=3.9`)
- Updated dev dependencies to latest versions:
  - `pytest` 8.3.4 -> 9.0.2
  - `pytest-cov` 4.0.0 -> 7.0.0
  - `pytest-testdox` 3.0.1 -> 3.1.0
  - `flake8` 6.0.0 -> 7.3.0
  - `flake8-black` 0.3.6 -> 0.4.0
  - `coverage` 7.2.5 -> 7.13.4
  - `tox` 4.5.1 -> 4.49.1
  - `psycopg2-binary` 2.9.3 -> 2.9.11
  - `mkdocs-material` 9.2.7 -> 9.7.4
- CI: bumped `actions/checkout` to v4, `actions/setup-python` to v5, added `allow-prereleases: true` for Python 3.14
- CI: modernized publish workflow to use `python -m build --sdist`

### Bug Fixes

#### Core
- **connection.py**: Renamed `ConnectionError` to `DbConnectionError` to avoid shadowing the Python builtin; backward-compatible alias preserved
- **connection.py**: Fixed `cursor()` context manager to guard against `UnboundLocalError` if `get_cursor()` raises
- **connection.py**: Fixed `!= None` comparison to use `is not None`
- **repository.py**: Fixed `transaction()` context manager to properly rollback on exceptions instead of silently swallowing them
- **repository.py**: Fixed `conn()` context manager to guard against `UnboundLocalError` if `getconn()` raises; added `elif` for pool branch and raises `RepositoryError` if no connection or pool is available
- **profiler/profilers.py**: Fixed `filter_duration()` using non-existent attribute `e.duration` instead of `e.elapsed`
- **dbgrid.py**: Fixed search mask using `.format()` which would raise `KeyError` on brace characters in search text; replaced with `.replace("{}", search_str)`

#### PostgreSQL Backend
- **pg/manager.py**: Fixed `create_database()` overwriting the `args` parameter with kwargs processing; uses separate `parts` list
- **pg/manager.py**: Fixed `create_database()` and `drop_database()` not saving/restoring the original isolation level
- **pg/manager.py**: Fixed `conn()` context manager to use `if/elif/else` pattern with `UnboundLocalError` guard
- **pg/pginfo.py**: Fixed `conn()` context manager with same `if/elif/else` pattern and guard
- **pg/pginfo_records.py**: Fixed typo in `DatabaseRecord.id_owner` field name (`"datba"` corrected to `"datdba"`)
- **pg/pool.py**: Fixed `getconn()` to also catch `psycopg2.InterfaceError` and added generic `except Exception` that safely returns connection to pool before re-raising
- **pg/pool.py**: Fixed `putconn()` to rollback any open transaction before returning connection to pool

#### SQLite Backend
- **sqlite/connection.py**: Added automatic URI detection - `uri=True` is now passed to `sqlite3.connect()` when `db_file` starts with `"file:"`
- **sqlite/manager.py**: Removed `CASCADE` from `drop_table()` and `drop_view()` as SQLite does not support this syntax
- **sqlite/migrations.py**: Replaced `executescript()` with statement-by-statement `exec()` to avoid implicit commits that broke transaction semantics

#### SQL Builder
- **sql/select.py**: Fixed duplicate alias error message using literal `{tbl}` instead of the actual alias value

#### CLI
- **cli/commands/check.py**: Fixed call to non-existent `self._tty.title()` method; changed to `self._tty.header()`
- **cli/commands/flatten.py**: Added missing `return True` after successful flatten operation
- **cli/commands/dto.py**: Fixed success message saying "DAO" instead of "DTO"
- **cli/config.py**: Fixed passfile handling storing password under the raw config key instead of using `self.KEY_PASSWORD` / `self.KEY_PASSFILE` constants

#### Migrations
- **migrations.py**: Added documentation comment noting that `execute()` is not transactional between SQL execution and migration registration

### Documentation
- Fixed `ConnectionError` references to `DbConnectionError` throughout docs
- Fixed `Profiler` references to `ProfilerInterface` in profiler and related docs
- Added transaction methods (`begin()`, `commit()`, `rollback()`, `transaction()`) to repository documentation
- Fixed `update_where` example (wrong method name and missing operator)
- Fixed `DbGrid` class path from `rick_db.sql.DbGrid` to `rick_db.DbGrid`
- Fixed `Registry.fetch_pk()` typo to `Repository.fetch_pk()`
- Fixed `repo.Select()` to `repo.select()` (lowercase)
- Fixed CLI commands in CLAUDE.md: `install` to `init`, `apply` to `migrate`
- Modernized install docs: replaced `python3 setup.py install` with `pip install .`

### Test Improvements
- Consolidated PG test classes using parametrized fixtures (`test_manager.py`, `test_pginfo.py`, `test_migrations.py`)
- Decoupled `base_repository.py` from backend-specific imports (`PgConnection`, `PgConnectionPool`, `Sqlite3Connection`)
- Decoupled `base_cursor.py` from psycopg2; moved `test_duplicate_record` to PG-specific test classes
- Extracted shared helper functions in PG repository and dbgrid tests (`_setup_users`, `_teardown_users`, `_setup_grid`, `_teardown_grid`)
- Created `tests/backend/sqlite/common.py` for shared SQLite DDL constants
- Fixed `sqlite_conn` fixture teardown to use `yield` + `close()` pattern
- Removed redundant `close()` call in SQLite cursor test fixture
- Fixed trailing whitespace and Black formatting across `rick_db/sql/` and test files

### Test Fixes
- **tests/conftest.py**: Changed `sqlite_conn` fixture from `"file::memory:"` to `":memory:"` to fix test isolation (URI was treated as a literal filename without `uri=True`, causing shared state between tests)
- **tests/repository/test_sqlite_repository.py**: Changed fixture from `"file::memory:?cache=shared"` to `":memory:"` (shared cache unnecessary for single connection)
- **tests/dbgrid/test_sqlite_dbgrid.py**: Same fix as above
- **tests/backend/sqlite/test_connection.py**: Added `DROP TABLE test3` cleanup in `test_transaction_rollback_multi` for Python < 3.12 where DDL rollback is not supported
- **tests/backend/sqlite/test_manager.py**: Fixed `drop_table("animals")` to `drop_table("animal")` (table name mismatch)
- **tests/repository/base_repository.py**: Fixed tautological assertion `len(users) == len(users)` to compare against `len(fixture_users)`
- **tests/repository/base_repository.py**: Fixed `isinstance` checks using `self.conn` instead of the `conn` fixture parameter
