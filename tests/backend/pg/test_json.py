import pytest

from rick_db.sql import JsonField, Literal, PgJsonField, PgSqlDialect, Select


@pytest.fixture
def conn(pg_conn):
    with pg_conn.cursor() as c:
        c.exec("CREATE TABLE json_docs (id INT PRIMARY KEY, data JSONB)")
        c.exec(
            """INSERT INTO json_docs VALUES
            (1, '{"a": {"b": {"c": "x"}}}'), (2, '{"a": {"z": 1}}'), (3, '{"0": 1}')"""
        )
    yield pg_conn
    with pg_conn.cursor() as c:
        c.exec("DROP TABLE json_docs")


def ids(conn, *where):
    qry = Select(PgSqlDialect()).from_("json_docs", ["id"]).where(*where).order("id")
    with conn.cursor() as c:
        return [r["id"] for r in c.fetchall(*qry.assemble())]


@pytest.mark.parametrize("cls", [JsonField, PgJsonField])
class TestPgJson:
    @pytest.mark.parametrize(
        "path, result",
        [("a", [1, 2]), ("$.a", [1, 2]), ("'a'", [1, 2]), ("0", [3]), (0, [3]), ("b", [])],
    )
    def test_has_path(self, conn, cls, path, result):
        assert ids(conn, cls("data", PgSqlDialect()).has_path(path)) == result

    def test_nested_extract(self, conn, cls):
        jf = cls("data", PgSqlDialect())
        assert ids(conn, jf["a"]["b"].extract("c"), "=", "x") == [1]
        assert ids(conn, jf["a"]["b"].extract_text("c"), "=", "x") == [1]

    def test_nested_has_path(self, conn, cls):
        jf = cls("data", PgSqlDialect())
        assert ids(conn, jf["a"].has_path("z")) == [2]

    def test_nested_str(self, conn, cls):
        jf = cls("data", PgSqlDialect())
        assert ids(conn, Literal(str(jf["a"]["b"])), "is not null") == [1]


def test_nested_path_query(conn):
    jf = PgJsonField("data", PgSqlDialect())
    assert ids(conn, jf["a"].path_query("$.b.c")) == [1]
    assert ids(conn, jf["a"].extract_object("b"), "is not null") == [1]


@pytest.mark.parametrize("cls", [JsonField, PgJsonField])
def test_nested_array_index_and_path_prefix(conn, cls):
    with conn.cursor() as c:
        c.exec("""INSERT INTO json_docs VALUES (4, '{"items": [{"n": "y"}]}')""")
    jf = cls("data", PgSqlDialect())
    assert ids(conn, jf["items"][0].extract("n"), "=", "y") == [4]
    assert ids(conn, jf["$.items"][0].extract("n"), "=", "y") == [4]


@pytest.mark.parametrize("cls", [JsonField, PgJsonField])
def test_nested_access_quotes_the_column(conn, cls):
    with conn.cursor() as c:
        c.exec("""ALTER TABLE json_docs ADD COLUMN "Data" JSONB""")
        c.exec("""UPDATE json_docs SET "Data" = '{"a": {"b": "upper"}}' WHERE id = 3""")
    jf = cls("Data", PgSqlDialect())
    assert ids(conn, jf["a"].extract("b"), "=", "upper") == [3]


def test_json_column(conn):
    with conn.cursor() as c:
        c.exec("ALTER TABLE json_docs ADD COLUMN plain JSON")
        c.exec("UPDATE json_docs SET plain = data::json")
    jf = PgJsonField("plain", PgSqlDialect(), is_jsonb=False)
    assert ids(conn, jf.has_path("a")) == [1, 2]
    assert ids(conn, jf["a"].has_path("z")) == [2]
    qry = Select(PgSqlDialect()).from_("json_docs", ["id"]).where(jf.contains(None))
    with conn.cursor() as c:
        rows = c.fetchall(qry.assemble()[0], ['{"0": 1}'])
    assert [r["id"] for r in rows] == [3]


def test_numeric_string_key(conn):
    jf = JsonField("data", PgSqlDialect())
    assert ids(conn, Literal(str(jf["0"])), "=", "1") == [3]
