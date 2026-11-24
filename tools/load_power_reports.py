"""Extract acquired CEA and Grid-India reports into the shared power DuckDB."""

from __future__ import annotations

import argparse

from ingest.load_duckdb import connect
from ingest.power_reports import consolidate_power_reports


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="data/power_analytics.duckdb")
    parser.add_argument("--cea-dir", default="data/raw/cea")
    parser.add_argument("--grid-dir", default="data/raw/grid_india")
    args = parser.parse_args()

    con = connect(args.db)
    try:
        cea_rows, grid_rows = consolidate_power_reports(
            con, cea_dir=args.cea_dir, grid_dir=args.grid_dir
        )
    finally:
        con.close()
    print(
        f"consolidated raw.cea_power_supply_monthly={cea_rows}; "
        f"raw.grid_india_psp_daily={grid_rows} into {args.db}"
    )


if __name__ == "__main__":
    main()
