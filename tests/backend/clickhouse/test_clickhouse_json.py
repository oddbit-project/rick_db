import pytest

from rick_db.sql import ClickHouseSqlDialect, JsonField, Literal, Select


@pytest.fixture
def conn(ch_backend):
    with ch_backend.cursor() as c:
        c.exec("CREATE TABLE json_docs (id Int32, data String) ENGINE = Memory")
        c.exec(
            """INSERT INTO json_docs VALUES
            (1, '{"a": {"b": {"c": "x"}}, "n": "y"}'), (2, '{"a": {"z": 1}}')"""
        )
    yield ch_backend
    with ch_backend.cursor() as c:
        c.exec("DROP TABLE json_docs")


def ids(conn, *where):
    qry = Select(ClickHouseSqlDialect()).from_("json_docs", ["id"]).where(*where)
    with conn.cursor() as c:
        return [r["id"] for r in c.fetchall(*qry.order("id").assemble())]


class TestClickHouseJson:
    def test_nested_extract(self, conn):
        jf = JsonField("data", ClickHouseSqlDialect())
        assert ids(conn, jf["a"]["b"].extract("c"), "=", "x") == [1]
        assert ids(conn, Literal(str(jf["a"]["b"]["c"])), "=", "x") == [1]

    def test_single_level_returns_unquoted_value(self, conn):
        jf = JsonField("data", ClickHouseSqlDialect())
        assert ids(conn, Literal(str(jf["n"])), "=", "y") == [1]

    def test_nested_has_path(self, conn):
        jf = JsonField("data", ClickHouseSqlDialect())
        assert ids(conn, jf["a"].has_path("$.z")) == [2]

    def test_has_path_accepts_a_plain_key(self, conn):
        jf = JsonField("data", ClickHouseSqlDialect())
        for path in ("n", "$.n", "'n'", "'$.n'"):
            assert ids(conn, jf.has_path(path)) == [1]
        assert ids(conn, jf["a"].has_path("z")) == [2]
        assert ids(conn, jf.has_path("first-name")) == []
