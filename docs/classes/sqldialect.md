# Class rick_db.sql.**SqlDialect**

Base Dialect Class. Implements schema, table and field quoting specifics to be used primarily within the query builder.

Available dialect implementations:

- **PgSqlDialect** — PostgreSQL dialect (`%s` placeholders, `INSERT...RETURNING`, `ILIKE`, JSONB operators)
- **Sqlite3SqlDialect** — SQLite3 dialect (`?` placeholders, no `ILIKE`, no JSON)
- **ClickHouseSqlDialect** — ClickHouse dialect (`%s` placeholders, no `INSERT...RETURNING`, `ILIKE`, JSON functions via `JSONExtractString`/`JSONHas`/`JSON_EXISTS`)
- **MySqlSqlDialect** — MySQL dialect (`%s` placeholders, backtick identifier quoting, no `INSERT...RETURNING`, no `ILIKE`, JSON functions via `JSON_EXTRACT`/`JSON_UNQUOTE`/`JSON_CONTAINS`/`JSON_CONTAINS_PATH`)

### Dialect properties

Custom dialects can set these properties in the constructor:

| Property | Default | Description |
|----------|---------|-------------|
| `placeholder` | `?` | Parameter placeholder |
| `insert_returning` | `True` | `INSERT...RETURNING` is supported |
| `ilike` | `True` | `ILIKE` is supported |
| `json_support` | `False` | JSON operations are supported |
| `literal_backslash` | `False` | Set to `True` if backslash is never an escape character in string literals |
| `limit_all` | `ALL` | `LIMIT` value that means no limit |

### SqlDialect.**table(table_name, alias=None, schema=None)**

Quotes a table name, with an optional *alias* and *schema*.

Example:
```python
# get dialect from a PgConnection() object
dialect = conn.dialect()

# output: "tbl"
print(dialect.table('tbl', None, None)) 

# output: "schema"."tbl" AS "alias"   
print(dialect.table('tbl', 'alias', 'schema'))
```

### SqlDialect.**field(field, field_alias=None, table=None, schema=None)**

Quotes a field name, with an optional *field_alias*, *table* and *schema*. If field_alias is a list or tuple, a CAST()
is performed instead, using the first item as type. If the list or tuple contains 2 items, the first one is used as type,
and the second one as alias.

Example:
```python
# get dialect from a PgConnection() object
dialect = conn.dialect()

# output: "field"
print(dialect.field('field', None))

# output: "field" AS "alias"
print(dialect.field('field', 'alias')) 

# output: "field"::text (PostgreSQL), CAST("field" AS text) (other dialects)
print(dialect.field('field', ['text']))

# output: "field"::text AS "alias"
print(dialect.field('field', ['text', 'alias']))

# output: COUNT(*)::int AS "total"
print(dialect.field(Literal('COUNT(*)'), ['int', 'total'])) 

# output: "table"."field" AS "alias"
print(dialect.field('field', 'alias', 'table'))

# output: "public"."table"."field" AS "alias"
print(dialect.field('field', 'alias', 'table', 'public')) 

```

