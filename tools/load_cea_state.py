"""Load the CEA state-level energy requirement/availability CSV into the power DB.

Reads ``data/raw/cea/energy_requirement_availability_2019_2023.csv`` and writes
``raw.cea_energy_requirement_availability`` (source-faithful; no derived columns).
The CSV is state-level monthly energy requirement vs availability (2020-01..2023-06),
complementing the region-level ``raw.cea_power_supply_monthly`` extraction.

Idempotent: replaces the table on each run. No data is imputed or edited.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = ROOT / "data" / "raw" / "cea" / "energy_requirement_availability_2019_2023.csv"

# Source columns (kept in RAW; renamed only to carry explicit units / avoid reserved
# words). ``state_code`` stays a float as in the source; NaN marks non-state entities
# (DVC, UTs of J&K and Ladakh). Standardisation happens in the clean model.
COLUMN_MAP = {
    "id": "source_row_id",
    "month": "period_month",
    "state_name": "state_name",
    "state_code": "state_code",
    "energy_requirement": "energy_requirement_mu",
    "energy_availability": "energy_availability_mu",
}


def load(csv: Path | None = None, db: Path | None = None) -> int:
    csv = Path(csv or DEFAULT_CSV)
    db = Path(db or ROOT / "data" / "power_analytics.duckdb")
    df = pd.read_csv(csv)
    df = df.rename(columns=COLUMN_MAP)
    df["period_month"] = pd.to_datetime(df["period_month"]).dt.normalize()

    con = duckdb.connect(str(db))
    try:
        con.register("_cea_state", df)
        con.execute(
            "create or replace table raw.cea_energy_requirement_availability as "
            "select * from _cea_state"
        )
        n = con.execute("select count(*) from raw.cea_energy_requirement_availability").fetchone()[
            0
        ]
    finally:
        con.unregister("_cea_state")
        con.close()
    return int(n)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", default=str(DEFAULT_CSV))
    parser.add_argument("--db", default=str(ROOT / "data" / "power_analytics.duckdb"))
    args = parser.parse_args()
    n = load(Path(args.csv), Path(args.db))
    print(f"loaded {n} rows into raw.cea_energy_requirement_availability in {args.db}")


if __name__ == "__main__":
    main()
