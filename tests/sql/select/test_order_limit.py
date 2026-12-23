import pytest

from rick_db.sql import (
    ClickHouseSqlDialect,
    DefaultSqlDialect,
    Literal,
    MySqlSqlDialect,
    PgSqlDialect,
    Select,
    SqlError,
)
from rick_db.sql.dialect import Sqlite3SqlDialect
from .common import TABLE_NAME


def limit():
    return [
        ["10", None, 'SELECT "test_table".* FROM "test_table" LIMIT 10'],
        [10, 15, 'SELECT "test_table".* FROM "test_table" LIMIT 10 OFFSET 15'],
        [10, "15", 'SELECT "test_table".* FROM "test_table" LIMIT 10 OFFSET 15'],
        [10, 0, 'SELECT "test_table".* FROM "test_table" LIMIT 10 OFFSET 0'],
        [-1, 5, 'SELECT "test_table".* FROM "test_table" LIMIT ALL OFFSET 5'],
        [None, None, 'SELECT "test_table".* FROM "test_table"'],
    ]


def order():
    return [
        ["field1", None, 'SELECT "test_table".* FROM "test_table" ORDER BY "field1"'],
        [
            "field1",
            "desc",
            'SELECT "test_table".* FROM "test_table" ORDER BY "field1" desc',
        ],
        [
            Literal("SUM(field1)"),
            "desc",
            'SELECT "test_table".* FROM "test_table" ORDER BY SUM(field1) desc',
        ],
    ]


def page_limit():
    return [
        [1, 10, 'SELECT "test_table".* FROM "test_table" LIMIT 10 OFFSET 0'],
        [2, 10, 'SELECT "test_table".* FROM "test_table" LIMIT 10 OFFSET 10'],
        [10, 25, 'SELECT "test_table".* FROM "test_table" LIMIT 25 OFFSET 225'],
    ]


class TestOrderLimit:
    @pytest.mark.parametrize("limit, offset, result", limit())
    def test_limit(self, limit, offset, result):
        sql, _ = (
            Select(PgSqlDialect())
            .from_(TABLE_NAME, "*")
            .limit(limit, offset)
            .assemble()
        )
        assert sql == result

    @pytest.mark.parametrize("offset", ["(SELECT 1)", "0; DELETE FROM users", ""])
    def test_limit_rejects_non_integer_offset(self, offset):
        with pytest.raises(ValueError):
            Select(PgSqlDialect()).from_(TABLE_NAME, "*").limit(10, offset).assemble()

    @pytest.mark.parametrize(
        "dialect, limit_all",
        [
            (DefaultSqlDialect(), "ALL"),
            (PgSqlDialect(), "ALL"),
            (Sqlite3SqlDialect(), "-1"),
            (MySqlSqlDialect(), "18446744073709551615"),
            (ClickHouseSqlDialect(), "9223372036854775807"),
        ],
    )
    def test_unlimited_uses_dialect_syntax(self, dialect, limit_all):
        def sql(*args):
            return Select(dialect).from_(TABLE_NAME, "*").limit(*args).assemble()[0]

        assert sql(None, 5).endswith(" LIMIT %s OFFSET 5" % limit_all)
        assert sql(-1).endswith(" LIMIT %s" % limit_all)
        assert sql(3, 5).endswith(" LIMIT 3 OFFSET 5")

    def test_limit_rejects_negative_offset(self):
        with pytest.raises(SqlError):
            Select(PgSqlDialect()).from_(TABLE_NAME, "*").limit(10, -1).assemble()

    @pytest.mark.parametrize("field, order, result", order())
    def test_order(self, field, order, result):
        sql, _ = (
            Select(PgSqlDialect()).from_(TABLE_NAME, "*").order(field, order).assemble()
        )
        assert sql == result

    def test_order_with_mixed_directions(self):
        qry = Select(PgSqlDialect()).from_(TABLE_NAME, "*")
        sql, _ = qry.order({"a": "ASC", "b": "DESC", "c": "asc"}).assemble()
        assert sql.endswith(' ORDER BY "a" ASC,"b" DESC,"c" asc')

    @pytest.mark.parametrize("page, page_rows, result", page_limit())
    def test_page(self, page, page_rows, result):
        sql, _ = (
            Select(PgSqlDialect())
            .from_(TABLE_NAME, "*")
            .page(page, page_rows)
            .assemble()
        )
        assert sql == result
