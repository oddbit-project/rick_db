import pytest

from rick_db.backend.clickhouse import ClickHouseConnection, ClickHouseManager


@pytest.fixture
def ch_backend(ch_settings):
    conn = ClickHouseConnection(**ch_settings)
    yield conn

    # teardown
    mgr = ClickHouseManager(conn)
    mgr.drop_table("_migration")
    mgr.drop_view("list_animal")
    mgr.drop_table("animal")
    mgr.drop_table("users")

    conn.close()
