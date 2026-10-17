"""Load parsed raw data into the DuckDB `raw` schema (dbt sources)."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from ingest.plfs import parse_fwf, read_layout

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


def load_power(con, df: pd.DataFrame) -> int:
    missing = set(POWER_RAW_COLS) - set(df.columns)
    if missing:
        raise ValueError(f"power frame missing columns: {sorted(missing)}")
    return replace_table(con, "power_daily_cell", df[POWER_RAW_COLS])
