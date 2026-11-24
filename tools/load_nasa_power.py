"""Consolidate acquired NASA POWER tile responses into a separate local DuckDB."""

from __future__ import annotations

import argparse

from ingest.load_duckdb import connect, load_nasa_power_json


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", default="data/raw/nasa_power")
    parser.add_argument("--db", default="data/power_analytics.duckdb")
    args = parser.parse_args()

    con = connect(args.db)
    try:
        row_count = load_nasa_power_json(con, args.source_dir)
    finally:
        con.close()
    print(f"loaded raw.power_daily_cell={row_count} into {args.db}")


if __name__ == "__main__":
    main()
