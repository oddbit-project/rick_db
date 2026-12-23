import pytest

from rick_db.sql import (
    Select,
    Literal,
    PgSqlDialect,
    DefaultSqlDialect,
    MySqlSqlDialect,
    ClickHouseSqlDialect,
    JsonField,
    PgJsonField,
    SqlError,
)
from rick_db.sql.dialect import SqlDialect, Sqlite3SqlDialect


class TestBaseSqlDialectJson:
    """Test base SqlDialect JSON methods with json_support enabled.

    These tests exercise the base class code paths (lines 179-192, 211-224,
    248, 280) that are normally skipped because PgSqlDialect overrides
    json_extract/json_extract_text.
    """

    def setup_method(self):
        self.dialect = SqlDialect()
        self.dialect.json_support = True

    def test_json_extract(self):
        result = self.dialect.json_extract("data", "$.name")
        assert result == "JSON_EXTRACT(\"data\", '$.name')"

    def test_json_extract_with_alias(self):
        result = self.dialect.json_extract("data", "$.name", "username")
        assert result == 'JSON_EXTRACT("data", \'$.name\') AS "username"'

    def test_json_extract_pre_quoted_path(self):
        result = self.dialect.json_extract("data", "'$.name'")
        assert result == "JSON_EXTRACT(\"data\", '$.name')"

    def test_json_extract_table_qualified(self):
        result = self.dialect.json_extract("t.data", "$.name")
        assert result == "JSON_EXTRACT(\"t\".\"data\", '$.name')"

    def test_json_extract_literal(self):
        result = self.dialect.json_extract(Literal("my_func()"), "$.name")
        assert result == "JSON_EXTRACT(my_func(), '$.name')"

    def test_json_extract_text(self):
        result = self.dialect.json_extract_text("data", "$.name")
        assert result == "JSON_EXTRACT(\"data\", '$.name')"

    def test_json_extract_text_with_alias(self):
        result = self.dialect.json_extract_text("data", "$.name", "username")
        assert result == 'JSON_EXTRACT("data", \'$.name\') AS "username"'

    def test_json_extract_text_pre_quoted_path(self):
        result = self.dialect.json_extract_text("data", "'$.name'")
        assert result == "JSON_EXTRACT(\"data\", '$.name')"

    def test_json_contains_with_alias(self):
        result = self.dialect.json_contains("data", "val", "has_val")
        assert result == 'JSON_CONTAINS("data", ?) AS "has_val"'

    def test_json_contains_path_with_alias(self):
        result = self.dialect.json_contains_path("data", "$.name", "has_name")
        assert result == "JSON_CONTAINS_PATH(\"data\", 'one', '$.name') AS \"has_name\""

    def test_json_contains_path_pre_quoted(self):
        result = self.dialect.json_contains_path("data", "'$.name'")
        assert result == "JSON_CONTAINS_PATH(\"data\", 'one', '$.name')"

    def test_json_extract_escapes_single_quotes(self):
        result = self.dialect.json_extract("data", "a' OR '1'='1")
        assert result == "JSON_EXTRACT(\"data\", 'a'' OR ''1''=''1')"


class TestSqlDialectFieldErrors:
    """Test SqlDialect.field() and database() error/edge branches"""

    def test_field_empty_alias_list_raises(self):
        dialect = SqlDialect()
        with pytest.raises(SqlError):
            dialect.field("col", [])

    def test_field_invalid_alias_type_raises(self):
        dialect = SqlDialect()
        with pytest.raises(SqlError):
            dialect.field("col", 123)

    def test_database_literal(self):
        dialect = SqlDialect()
        result = dialect.database(Literal("db_func()"))
        assert result == "(db_func())"

    def test_database_literal_with_alias(self):
        dialect = SqlDialect()
        result = dialect.database(Literal("db_func()"), "mydb")
        assert result == '(db_func()) AS "mydb"'


class TestPgSqlDialectFieldErrors:
    """Test PgSqlDialect.field() error branches"""

    def test_field_empty_alias_list_raises(self):
        dialect = PgSqlDialect()
        with pytest.raises(SqlError):
            dialect.field("col", [])

    def test_field_invalid_alias_type_raises(self):
        dialect = PgSqlDialect()
        with pytest.raises(SqlError):
            dialect.field("col", 123)


class TestJsonFieldDefault:
    """Test JsonField with default (non-JSON) dialect"""

    def test_extract_no_dialect(self):
        jf = JsonField("data")
        result = jf.extract("$.name")
        assert str(result) == "JSON_EXTRACT(data, '$.name')"

    def test_extract_text_no_dialect(self):
        jf = JsonField("data")
        result = jf.extract_text("$.name")
        assert str(result) == "JSON_EXTRACT(data, '$.name')"

    def test_contains_no_dialect(self):
        jf = JsonField("data")
        result = jf.contains('"value"')
        assert str(result) == "JSON_CONTAINS(data, ?)"

    def test_has_path_no_dialect(self):
        jf = JsonField("data")
        result = jf.has_path("$.name")
        assert str(result) == "JSON_CONTAINS_PATH(data, 'one', '$.name')"

    def test_getitem_no_dialect(self):
        jf = JsonField("data")
        result = jf["name"]
        assert isinstance(result, JsonField)
        assert not isinstance(result, PgJsonField)
        assert result.field_name == "JSON_EXTRACT(data, '$.name')"

    def test_str(self):
        jf = JsonField("data")
        assert str(jf) == "data"

    def test_with_non_json_dialect(self):
        """JsonField with a dialect that has json_support=False falls back to generic SQL"""
        dialect = DefaultSqlDialect()
        jf = JsonField("data", dialect)
        result = jf.extract("$.name")
        assert str(result) == "JSON_EXTRACT(data, '$.name')"

    def test_with_sqlite_dialect(self):
        """Sqlite3SqlDialect has json_support=False, so falls back to generic SQL"""
        dialect = Sqlite3SqlDialect()
        jf = JsonField("data", dialect)
        result = jf.extract("$.name")
        assert str(result) == "JSON_EXTRACT(data, '$.name')"


class TestPgSqlDialectJson:
    """Test PgSqlDialect JSON helpers directly"""

    def setup_method(self):
        self.dialect = PgSqlDialect()

    def test_json_extract_simple_key(self):
        result = self.dialect.json_extract("data", "name")
        assert result == "\"data\"->>'name'"

    def test_json_extract_strips_jsonpath_prefix(self):
        result = self.dialect.json_extract("data", "$.name")
        assert result == "\"data\"->>'name'"

    def test_json_extract_numeric_index(self):
        result = self.dialect.json_extract("data", 0)
        assert result == '"data"->>0'

    def test_json_extract_numeric_string_index(self):
        result = self.dialect.json_extract("data", "0")
        assert result == '"data"->>0'

    def test_json_extract_with_alias(self):
        result = self.dialect.json_extract("data", "name", "username")
        assert result == '"data"->>\'name\' AS "username"'

    def test_json_extract_table_qualified(self):
        result = self.dialect.json_extract("t.data", "name")
        assert result == '"t"."data"->>\'name\''

    def test_json_extract_escapes_single_quotes(self):
        result = self.dialect.json_extract("data", "a' OR '1'='1")
        assert result == "\"data\"->>'a'' OR ''1''=''1'"

    def test_json_extract_literal(self):
        result = self.dialect.json_extract(Literal("my_func()"), "name")
        assert result == "my_func()->>'name'"

    def test_json_extract_text(self):
        result = self.dialect.json_extract_text("data", "name")
        assert result == "\"data\"->>'name'"

    def test_json_extract_text_strips_jsonpath(self):
        result = self.dialect.json_extract_text("data", "$.email")
        assert result == "\"data\"->>'email'"

    def test_json_extract_object(self):
        result = self.dialect.json_extract_object("data", "name")
        assert result == "\"data\"->'name'"

    def test_json_extract_object_numeric(self):
        result = self.dialect.json_extract_object("data", 0)
        assert result == '"data"->0'

    def test_json_extract_object_with_alias(self):
        result = self.dialect.json_extract_object("data", "name", "user_obj")
        assert result == '"data"->\'name\' AS "user_obj"'

    def test_json_contains(self):
        result = self.dialect.json_contains("data", '{"key": "val"}')
        assert result == '"data" @> %s::jsonb'

    def test_json_contains_table_qualified(self):
        result = self.dialect.json_contains("t.data", '{"key": "val"}')
        assert result == '"t"."data" @> %s::jsonb'

    def test_json_contains_path(self):
        result = self.dialect.json_contains_path("data", "name")
        assert result == "\"data\" ? 'name'"

    def test_json_path_query(self):
        result = self.dialect.json_path_query("data", "$.name")
        assert result == "\"data\"::jsonb @? '$.name'"

    def test_json_path_query_with_alias(self):
        result = self.dialect.json_path_query("data", "$.name", "has_name")
        assert result == '"data"::jsonb @? \'$.name\' AS "has_name"'

    def test_json_not_supported_extract_raises(self):
        dialect = DefaultSqlDialect()
        with pytest.raises(SqlError):
            dialect.json_extract("data", "name")

    def test_json_not_supported_extract_text_raises(self):
        dialect = DefaultSqlDialect()
        with pytest.raises(SqlError):
            dialect.json_extract_text("data", "name")

    def test_json_not_supported_contains_raises(self):
        dialect = DefaultSqlDialect()
        with pytest.raises(SqlError):
            dialect.json_contains("data", '{"key": "val"}')

    def test_json_not_supported_contains_path_raises(self):
        dialect = DefaultSqlDialect()
        with pytest.raises(SqlError):
            dialect.json_contains_path("data", "name")

    def test_sqlite_json_not_supported_raises(self):
        dialect = Sqlite3SqlDialect()
        with pytest.raises(SqlError):
            dialect.json_extract("data", "name")

    def test_field_expr_literal(self):
        result = self.dialect.json_extract(Literal("some_expr"), "key")
        assert result == "some_expr->>'key'"

    def test_field_expr_non_string(self):
        """Non-string, non-Literal values are passed through via str()"""
        result = self.dialect._json_field_expr(42)
        assert result == "42"

    def test_json_extract_text_with_alias(self):
        result = self.dialect.json_extract_text("data", "name", "username")
        assert result == '"data"->>\'name\' AS "username"'

    def test_json_contains_with_alias(self):
        result = self.dialect.json_contains("data", '{"key": "val"}', "has_val")
        assert result == '"data" @> %s::jsonb AS "has_val"'

    def test_json_contains_path_with_alias(self):
        result = self.dialect.json_contains_path("data", "name", "has_name")
        assert result == "\"data\" ? 'name' AS \"has_name\""

    def test_pg_path_expr_non_string_non_int(self):
        """Non-string, non-int path values fall through via str()"""
        result = self.dialect._pg_path_expr(3.14)
        assert result == "3.14"

    def test_json_path_query_pre_quoted(self):
        result = self.dialect.json_path_query("data", "'$.name'")
        assert result == "\"data\"::jsonb @? '$.name'"


class TestPgJsonField:
    """Test PgJsonField with PgSqlDialect"""

    def setup_method(self):
        self.dialect = PgSqlDialect()

    def test_extract(self):
        jf = PgJsonField("data", self.dialect)
        result = jf.extract("name")
        assert str(result) == "\"data\"->>'name'"

    def test_extract_strips_jsonpath(self):
        jf = PgJsonField("data", self.dialect)
        result = jf.extract("$.name")
        assert str(result) == "\"data\"->>'name'"

    def test_extract_text(self):
        jf = PgJsonField("data", self.dialect)
        result = jf.extract_text("email")
        assert str(result) == "\"data\"->>'email'"

    def test_extract_object(self):
        jf = PgJsonField("data", self.dialect)
        result = jf.extract_object("settings")
        assert str(result) == "\"data\"->'settings'"

    def test_contains(self):
        jf = PgJsonField("data", self.dialect)
        result = jf.contains('{"key": "val"}')
        assert str(result) == '"data" @> %s::jsonb'

    def test_has_path(self):
        jf = PgJsonField("data", self.dialect)
        result = jf.has_path("name")
        assert str(result) == "\"data\" ? 'name'"

    def test_path_query(self):
        jf = PgJsonField("data", self.dialect)
        result = jf.path_query("$.items[*].name")
        assert str(result) == "\"data\"::jsonb @? '$.items[*].name'"

    def test_getitem(self):
        jf = PgJsonField("data", self.dialect)
        result = jf["name"]
        assert isinstance(result, PgJsonField)
        assert result.field_name == "data->'name'"

    def test_getitem_escapes_quotes(self):
        jf = PgJsonField("data", self.dialect)
        result = jf["a'b"]
        assert result.field_name == "data->'a''b'"

    def test_str_jsonb(self):
        jf = PgJsonField("data", self.dialect, is_jsonb=True)
        assert str(jf) == "data::jsonb"

    def test_str_json(self):
        jf = PgJsonField("data", self.dialect, is_jsonb=False)
        assert str(jf) == "data::json"

    def test_as_jsonb(self):
        jf = PgJsonField("data", self.dialect, is_jsonb=False)
        assert str(jf) == "data::json"
        result = jf.as_jsonb()
        assert result is jf
        assert str(jf) == "data::jsonb"

    def test_as_json(self):
        jf = PgJsonField("data", self.dialect, is_jsonb=True)
        assert str(jf) == "data::jsonb"
        result = jf.as_json()
        assert result is jf
        assert str(jf) == "data::json"

    def test_getitem_preserves_is_jsonb(self):
        jf = PgJsonField("data", self.dialect, is_jsonb=False)
        result = jf["name"]
        assert isinstance(result, PgJsonField)
        assert result.is_jsonb is False

    def test_extract_object_fallback_without_dialect(self):
        """extract_object falls back to extract when dialect lacks json_extract_object"""
        jf = PgJsonField("data")
        result = jf.extract_object("name")
        assert str(result) == "JSON_EXTRACT(data, '$.name')" or str(result) == "JSON_EXTRACT(data, 'name')"

    def test_path_query_fallback_without_dialect(self):
        """path_query falls back to has_path when dialect lacks json_path_query"""
        jf = PgJsonField("data")
        result = jf.path_query("$.name")
        assert str(result) == "JSON_CONTAINS_PATH(data, 'one', '$.name')"


class TestSelectJsonIntegration:
    """Test Select builder JSON integration methods"""

    def test_json_field_returns_pg_for_pg_dialect(self):
        select = Select(PgSqlDialect()).from_("users")
        jf = select.json_field("data")
        assert isinstance(jf, PgJsonField)

    def test_json_field_returns_base_for_default_dialect(self):
        select = Select(DefaultSqlDialect()).from_("users")
        jf = select.json_field("data")
        assert isinstance(jf, JsonField)
        assert not isinstance(jf, PgJsonField)

    def test_json_field_with_table(self):
        select = Select(PgSqlDialect()).from_("users")
        jf = select.json_field("data", "u")
        assert jf.field_name == "u.data"

    def test_json_where(self):
        select = Select(PgSqlDialect()).from_("users")
        sql, values = select.json_where("data", "name", "=", "Alice").assemble()
        assert "->>" in sql
        assert "WHERE" in sql
        assert values == ["Alice"]

    def test_json_where_with_json_field_object(self):
        select = Select(PgSqlDialect()).from_("users")
        jf = select.json_field("data")
        sql, values = select.json_where(jf, "age", ">", 18).assemble()
        assert "->>" in sql
        assert "WHERE" in sql
        assert values == [18]

    def test_json_field_returns_base_for_sqlite_dialect(self):
        select = Select(Sqlite3SqlDialect()).from_("users")
        jf = select.json_field("data")
        assert isinstance(jf, JsonField)
        assert not isinstance(jf, PgJsonField)


# paths that try to close the string literal and append SQL
QUOTED_PATHS = [
    ("'$.a') OR 1=1 -- ", "'''$.a'') OR 1=1 -- '"),
    ("'$.a') OR ('1'='1'", "'$.a'') OR (''1''=''1'"),
    ("\"$.a\") OR 1=1 -- ", "'\"$.a\") OR 1=1 -- '"),
    ("'", "''''"),
]


class TestJsonPathEscaping:
    @pytest.mark.parametrize("path, literal", QUOTED_PATHS)
    def test_contains_path_leading_quote_is_escaped(self, path, literal):
        result = MySqlSqlDialect().json_contains_path("data", path)
        assert result.endswith(", " + literal + ")")

    @pytest.mark.parametrize(
        "path, literal",
        [
            ("'$.a') OR 1=1 -- ", "'$.''$.a'') OR 1=1 -- '"),
            ("'$.a') OR ('1'='1'", "'$.a'') OR (''1''=''1'"),
            ("\"$.a\") OR 1=1 -- ", "'$.\"$.a\") OR 1=1 -- '"),
            ("'", "'$.\"''\"'"),
        ],
    )
    def test_clickhouse_contains_path_is_escaped(self, path, literal):
        result = ClickHouseSqlDialect().json_contains_path("data", path)
        assert result == f'JSON_EXISTS("data", {literal})'

    @pytest.mark.parametrize("path, literal", QUOTED_PATHS)
    def test_extract_leading_quote_is_escaped(self, path, literal):
        d = MySqlSqlDialect()
        assert d.json_extract("data", path) == f"JSON_EXTRACT(`data`, {literal})"
        assert (
            d.json_extract_text("data", path)
            == f"JSON_UNQUOTE(JSON_EXTRACT(`data`, {literal}))"
        )

    @pytest.mark.parametrize("path, literal", QUOTED_PATHS)
    def test_path_query_leading_quote_is_escaped(self, path, literal):
        result = PgSqlDialect().json_path_query("data", path)
        assert result == f'"data"::jsonb @? {literal}'

    def test_path_query_keeps_double_quoted_jsonpath(self):
        # double quotes are jsonpath syntax, not SQL quoting
        result = PgSqlDialect().json_path_query("data", '"a" == $.b')
        assert result == "\"data\"::jsonb @? '\"a\" == $.b'"
        result = PgSqlDialect().json_path_query("data", '"a"')
        assert result == "\"data\"::jsonb @? '\"a\"'"

    def test_pre_quoted_path_with_doubled_quote_is_unchanged(self):
        # already a valid literal: must not be escaped twice
        result = MySqlSqlDialect().json_extract("data", "'$.it''s'")
        assert result == "JSON_EXTRACT(`data`, '$.it''s')"

    def test_literal_path_is_emitted_verbatim(self):
        result = MySqlSqlDialect().json_extract("data", Literal("CONCAT('$.', k)"))
        assert result == "JSON_EXTRACT(`data`, CONCAT('$.', k))"
        result = PgSqlDialect().json_path_query("data", Literal("k::jsonpath"))
        assert result == '"data"::jsonb @? k::jsonpath'

    @pytest.mark.parametrize(
        "path, literal",
        [
            ("$.a\\') OR 1=1 -- ", "'$.a\\\\'') OR 1=1 -- '"),
            ("$.a\\", "'$.a\\\\'"),
        ],
    )
    def test_backslash_is_escaped(self, path, literal):
        d = MySqlSqlDialect()
        assert d.json_extract("data", path) == f"JSON_EXTRACT(`data`, {literal})"
        assert (
            d.json_extract_text("data", path)
            == f"JSON_UNQUOTE(JSON_EXTRACT(`data`, {literal}))"
        )
        assert (
            d.json_contains_path("data", path)
            == f"JSON_CONTAINS_PATH(`data`, 'one', {literal})"
        )
        d = ClickHouseSqlDialect()
        key = literal.replace("$.", "")
        assert d.json_extract("data", path) == f'JSONExtractString("data", {key})'
        assert d.json_extract_text("data", path) == f'JSONExtractString("data", {key})'
        assert d.json_contains_path("data", path) == f'JSON_EXISTS("data", {literal})'

    def test_backslash_is_literal_on_postgres(self):
        result = PgSqlDialect().json_extract("data", "a\\b")
        assert result == "\"data\"->>'a\\b'"

    def test_backslash_is_escaped_without_dialect(self):
        # the target server is unknown and may be MySQL
        jf = JsonField("data")
        path = "$.a\\') OR 1=1 -- "
        literal = "'$.a\\\\'') OR 1=1 -- '"
        assert str(jf.extract(path)) == f"JSON_EXTRACT(data, {literal})"
        assert str(jf.extract_text(path)) == f"JSON_EXTRACT(data, {literal})"
        assert str(jf.has_path(path)) == f"JSON_CONTAINS_PATH(data, 'one', {literal})"
        assert str(jf["a\\'"]) == "JSON_EXTRACT(data, '$.\"a\\\\\\\\''\"')"

    def test_backslash_is_literal_on_sqlite(self):
        jf = JsonField("data", Sqlite3SqlDialect())
        assert str(jf.extract("$.a\\b")) == "JSON_EXTRACT(data, '$.a\\b')"

    def test_backslash_is_escaped_with_default_dialect(self):
        # the generic dialect says nothing about the target server either
        jf = JsonField("data", DefaultSqlDialect())
        path = "$.a\\') OR 1=1 -- "
        literal = "'$.a\\\\'') OR 1=1 -- '"
        assert str(jf.extract(path)) == f"JSON_EXTRACT(data, {literal})"
        assert str(jf.has_path(path)) == f"JSON_CONTAINS_PATH(data, 'one', {literal})"


class TestNestedJsonField:
    def test_mysql(self):
        jf = JsonField("data", MySqlSqlDialect())["$.a"]
        inner = "JSON_EXTRACT(`data`, '$.a')"
        assert str(jf["$.b"]) == f"JSON_EXTRACT({inner}, '$.b')"
        assert str(jf.extract("$.b")) == f"JSON_EXTRACT({inner}, '$.b')"
        assert (
            str(jf.extract_text("$.b")) == f"JSON_UNQUOTE(JSON_EXTRACT({inner}, '$.b'))"
        )
        assert str(jf.contains("x")) == f"JSON_CONTAINS({inner}, %s)"
        assert str(jf.has_path("$.b")) == f"JSON_CONTAINS_PATH({inner}, 'one', '$.b')"

    def test_clickhouse_nests_raw_json(self):
        jf = JsonField("data", ClickHouseSqlDialect())
        assert str(jf["a"]) == "JSONExtractString(\"data\", 'a')"
        assert (
            str(jf["a"]["b"])
            == "JSONExtractString(JSONExtractRaw(\"data\", 'a'), 'b')"
        )

    def test_without_dialect(self):
        jf = JsonField("data")
        assert (
            str(jf["a"]["b"]) == "JSON_EXTRACT(JSON_EXTRACT(data, '$.a'), '$.b')"
        )

    def test_pg_cast_applies_to_whole_expression(self):
        jf = PgJsonField("data", PgSqlDialect())
        assert str(jf["a"]["b"]) == "((\"data\"->'a')->'b')::jsonb"
        assert str(jf.as_json()["a"]) == "(\"data\"->'a')::json"

    def test_field_name_is_a_string(self):
        for d in (MySqlSqlDialect(), ClickHouseSqlDialect(), PgSqlDialect()):
            assert isinstance(JsonField("data", d)["a"].field_name, str)

    def test_injected_key_stays_quoted_when_nested(self):
        jf = JsonField("data", MySqlSqlDialect())["$.a') OR 1=1 -- "]["$.b"]
        assert "'$.a'') OR 1=1 -- '" in str(jf)

    @pytest.mark.parametrize(
        "dialect, literal",
        [
            # quoted in the path as well, so the backslash is escaped twice
            (MySqlSqlDialect(), "'$.\"a\\\\\\\\'') OR 1=1 -- \"'"),
            (ClickHouseSqlDialect(), "'a\\\\'') OR 1=1 -- '"),
        ],
    )
    @pytest.mark.parametrize("cls", [JsonField, PgJsonField])
    def test_injected_backslash_key_stays_quoted_when_nested(
        self, cls, dialect, literal
    ):
        jf = cls("data", dialect)["a\\') OR 1=1 -- "]
        for expr in (jf.extract("$.b"), jf["$.b"]):
            assert literal in str(expr)
        assert "\\\\'') OR 1=1 -- " in jf.field_name

    def test_pg_field_without_dialect_escapes_backslash(self):
        jf = PgJsonField("data")["a\\') OR 1=1 -- "]
        assert str(jf) == "(data->'a\\\\'') OR 1=1 -- ')::jsonb"

    @pytest.mark.parametrize("cls", [JsonField, PgJsonField])
    def test_field_name_can_be_reassigned(self, cls):
        jf = cls("data", PgSqlDialect())
        jf.field_name = "other"
        assert str(jf.extract("a")) == "\"other\"->>'a'"
        assert str(jf["a"].extract("b")).count('"other"') == 1

    def test_subclass_without_super_init(self):
        class Custom(JsonField):
            def __init__(self):
                self.field_name = "data"
                self.dialect = PgSqlDialect()

        assert str(Custom().extract("a")) == "\"data\"->>'a'"

    def test_pg_non_string_key_is_quoted(self):
        class Key:
            def __str__(self):
                return "a')::jsonb IS NULL OR 1=1 -- "

        jf = PgJsonField("data", PgSqlDialect())
        assert str(jf[Key()]) == "(\"data\"->'a'')::jsonb IS NULL OR 1=1 -- ')::jsonb"
        assert str(jf[1.5]) == "(\"data\"->'1.5')::jsonb"

    def test_pg_numeric_string_is_a_key_and_int_an_index(self):
        jf = PgJsonField("data", PgSqlDialect())
        assert str(jf["2024"]) == "(\"data\"->'2024')::jsonb"
        assert str(jf[0]) == '("data"->0)::jsonb'

    @pytest.mark.parametrize("cls", [JsonField, PgJsonField])
    def test_mysql_keys_become_paths(self, cls):
        jf = cls("data", MySqlSqlDialect())
        for key, path in [
            ("a", "$.a"),
            ("$.a", "$.a"),
            ("'$.a'", "$.a"),
            (0, "$[0]"),
            ("$[1]", "$[1]"),
            ("$", "$"),
            ("$**.a", "$**.a"),
            ("a.b", "$.a.b"),
            ('"a.b"', '$."a.b"'),
            ("0", '$."0"'),
            ("first-name", '$."first-name"'),
            ("$ref", '$."$ref"'),
        ]:
            assert (
                str(jf[key].extract("$.b"))
                .replace("((", "(")
                .replace("))", ")")
                .startswith(f"JSON_EXTRACT(JSON_EXTRACT(`data`, '{path}')")
            )

    def test_without_dialect_keys_become_paths(self):
        jf = JsonField("data")
        assert str(jf["$.a"]) == "JSON_EXTRACT(data, '$.a')"
        assert str(jf[0]) == "JSON_EXTRACT(data, '$[0]')"

    def test_pg_json_field_numeric_string_is_a_key(self):
        jf = JsonField("data", PgSqlDialect())
        assert str(jf["0"]) == "\"data\"->>'0'"
        assert str(jf[0]) == '"data"->>0'
        assert str(jf["0"]["a"]) == "\"data\"->'0'->>'a'"

    @pytest.mark.parametrize(
        "path, key",
        [
            ("'$.a'", "a"),
            ('$."a b"', "a b"),
            ("'it''s'", "it''s"),
            ("dogs'", "dogs''"),
            ("'a", "''a"),
            ("'\"a\"'", '"a"'),
        ],
    )
    def test_only_enclosing_quotes_are_stripped(self, path, key):
        pg = PgSqlDialect()
        assert pg.json_extract("data", path) == f"\"data\"->>'{key}'"
        assert pg.json_contains_path("data", path) == f"\"data\" ? '{key}'"
        ch = ClickHouseSqlDialect()
        assert ch.json_extract("data", path) == f"JSONExtractString(\"data\", '{key}')"

    def test_json_column_is_cast_for_jsonb_operators(self):
        jf = PgJsonField("data", PgSqlDialect(), is_jsonb=False)
        assert str(jf.has_path("a")) == "\"data\"::jsonb ? 'a'"
        assert str(jf.contains("x")) == '"data"::jsonb @> %s::jsonb'
        assert str(jf["a"].has_path("b")) == "(\"data\"->'a')::jsonb ? 'b'"
