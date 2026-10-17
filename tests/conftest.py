import subprocess
import sys
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def built_db(tmp_path_factory):
    """Fixture data loaded and the full dbt project built into a throwaway DuckDB file."""
    tmp = tmp_path_factory.mktemp("heat")
    db = tmp / "heat.duckdb"
    env = {"HEAT_DUCKDB": str(db), "PATH": str(ROOT / ".venv" / "bin")}
    subprocess.run(
        [
            sys.executable,
            "-m",
            "tools.load_fixtures",
            "--db",
            str(db),
            "--fixture-dir",
            str(tmp / "fixtures"),
        ],
        cwd=ROOT,
        check=True,
        env=env,
    )
    subprocess.run(
        [
            str(ROOT / ".venv" / "bin" / "dbt"),
            "build",
            "--project-dir",
            "dbt",
            "--profiles-dir",
            "dbt",
            "--target-path",
            str(tmp / "target"),
            "--log-path",
            str(tmp / "logs"),
        ],
        cwd=ROOT,
        check=True,
        env=env,
        capture_output=True,
    )
    return {"db": db, "fixture_dir": tmp / "fixtures"}


@pytest.fixture
def con(built_db):
    c = duckdb.connect(str(built_db["db"]), read_only=True)
    yield c
    c.close()
