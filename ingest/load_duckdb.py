"""Load parsed raw data into the DuckDB `raw` schema (dbt sources)."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from ingest.plfs import parse_fwf, read_layout
from ingest.plfs_csv import (
    CONTRACT_PATH as PLFS_CSV_CONTRACT_PATH,
)
from ingest.plfs_csv import (
    LAYOUT_PATH as PLFS_CSV_LAYOUT_PATH,
)
from ingest.plfs_csv import (
    iter_plfs_person_csv,
    load_plfs_csv_contract,
    load_plfs_csv_layout,
    prepare_person_csv_chunk,
)

PLFS_RAW_COLS = [
    "qtr",
    "visit",
    "sector",
    "st",
    "dist",
    "sss",
    "fsu",
    "hhno",
    "persno",
    "sex",
    "age",
    "ps",
    "ss",
    "cws",
    "nic",
    "nss",
    "nsc",
    "no_qtr",
    "mult",
]
POWER_RAW_COLS = [
    "cell_id",
    "obs_date",
    "lat",
    "lon",
    "t2m_max",
    "t2m_min",
    "rh2m",
    "t2mwet",
    "t2mdew",
]
PLFS_2025_CSV_TABLE = "plfs_person_2025_csv"


def connect(path: str | Path) -> duckdb.DuckDBPyConnection:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    con.execute("create schema if not exists raw")
    return con


def replace_table(con: duckdb.DuckDBPyConnection, name: str, df: pd.DataFrame) -> int:
    con.register("_df", df)
    con.execute(f"create or replace table raw.{name} as select * from _df")
    con.unregister("_df")
    return len(df)


def load_plfs_person(con, person_file: str | Path, layout_file: str | Path) -> int:
    df = parse_fwf(person_file, read_layout(layout_file)["person"])
    return replace_table(con, "plfs_person", df[PLFS_RAW_COLS])


def _assert_database_outside_repo(con: duckdb.DuckDBPyConnection) -> None:
    databases = con.execute("pragma database_list").fetchall()
    for _, _, database_path in databases:
        if not database_path:
            continue
        resolved = Path(database_path).resolve()
        try:
            resolved.relative_to(Path(__file__).resolve().parents[1])
        except ValueError:
            continue
        raise ValueError(
            "Official PLFS data must be loaded into a DuckDB file outside the repository"
        )


def load_plfs_person_csv(
    con: duckdb.DuckDBPyConnection,
    person_file: str | Path,
    *,
    chunksize: int = 100_000,
    layout_file: str | Path = PLFS_CSV_LAYOUT_PATH,
    contract_file: str | Path = PLFS_CSV_CONTRACT_PATH,
) -> int:
    """Load official person CSV source columns into a separate external raw table.

    The CSV fields remain strings, with a derived numeric ``weight`` column.
    The table name does not overlap with the synthetic fixed-width source.
    """
    _assert_database_outside_repo(con)
    contract = load_plfs_csv_contract(contract_file)
    layout = load_plfs_csv_layout(layout_file)
    chunks = iter_plfs_person_csv(
        person_file,
        chunksize=chunksize,
        layout_path=layout_file,
        contract_path=contract_file,
    )
    total = 0
    con.execute("begin transaction")
    try:
        con.execute("create schema if not exists raw")
        existing = con.execute(
            "select count(*) from information_schema.tables "
            "where table_schema = 'raw' and table_name = ?",
            [PLFS_2025_CSV_TABLE],
        ).fetchall()[0][0]
        if existing:
            raise FileExistsError(f"Refusing to replace existing raw.{PLFS_2025_CSV_TABLE} table")
        try:
            first = next(chunks)
        except StopIteration:
            raise ValueError("PLFS person CSV contains no data rows") from None
        first = prepare_person_csv_chunk(first, contract=contract, layout=layout)
        con.register("_plfs_person_csv_chunk", first)
        con.execute(
            f"create table raw.{PLFS_2025_CSV_TABLE} as select * from _plfs_person_csv_chunk"
        )
        total += len(first)
        con.unregister("_plfs_person_csv_chunk")
        for chunk in chunks:
            chunk = prepare_person_csv_chunk(chunk, contract=contract, layout=layout)
            con.register("_plfs_person_csv_chunk", chunk)
            con.execute(
                f"insert into raw.{PLFS_2025_CSV_TABLE} select * from _plfs_person_csv_chunk"
            )
            total += len(chunk)
            con.unregister("_plfs_person_csv_chunk")
        con.execute("commit")
    except Exception:
        try:
            con.unregister("_plfs_person_csv_chunk")
        except duckdb.Error:
            pass
        con.execute("rollback")
        raise
    return total


def load_power(con, df: pd.DataFrame) -> int:
    missing = set(POWER_RAW_COLS) - set(df.columns)
    if missing:
        raise ValueError(f"power frame missing columns: {sorted(missing)}")
    return replace_table(con, "power_daily_cell", df[POWER_RAW_COLS])
