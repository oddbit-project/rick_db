import subprocess
import sys


def test_cli_starts_without_postgresql_driver():
    # a None entry makes "import psycopg2" fail, as if it was not installed
    code = "import sys; sys.modules['psycopg2'] = None; import rick_db.cli.manage"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True)
    assert result.returncode == 0, result.stderr.decode()
