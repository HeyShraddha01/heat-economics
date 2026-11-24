"""Build data/heat.duckdb raw tables from synthetic fixtures (no network, no real microdata).

Usage: python -m tools.load_fixtures [--db data/heat.duckdb] [--seed 1]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from fixtures.synthetic_plfs import LAYOUT_PATH, generate_official, write_fixture
from ingest.load_duckdb import (
    MGNREGA_DISTRICT_MONTH_TABLE,
    PLFS_2025_CSV_TABLE,
    connect,
    load_mgnrega_district_month_csv,
    load_plfs_person,
    load_power,
    replace_table,
)


def synthetic_power_grid() -> pd.DataFrame:
    """Deterministic T x RH grid (1,000 rows) covering every heat-index branch, plus -999 rows."""
    t = np.linspace(15, 48, 40)
    rh = np.linspace(4, 100, 25)
    tt, rr = np.meshgrid(t, rh)
    n = tt.size
    df = pd.DataFrame(
        {
            "cell_id": [f"syn_{i:04d}" for i in range(n)],
            "obs_date": pd.Timestamp("2024-05-01").date(),
            "lat": 20.0,
            "lon": 78.0,
            "t2m_max": tt.ravel().round(3),
            "t2m_min": (tt.ravel() - 10).round(3),
            "rh2m": rr.ravel().round(3),
            "t2mwet": np.nan,
            "t2mdew": np.nan,
            "source_tile_ids": "synthetic_fixture",
        }
    )
    df.loc[df.index[:5], ["t2m_max", "t2m_min", "rh2m"]] = -999.0
    return df


def synthetic_mgnrega_district_month() -> pd.DataFrame:
    """Tiny labelled fixture with a negative FYTD difference to test preservation."""
    return pd.DataFrame(
        {
            "state_code": ["99", "99", "99"],
            "state_name": ["SYNTHETIC"] * 3,
            "district_code": ["9901"] * 3,
            "district_name_latest": ["SYNTHETIC DISTRICT"] * 3,
            "fin_year": ["2025-2026"] * 3,
            "month": ["April", "May", "June"],
            "month_num": [1, 2, 3],
            "month_start": pd.to_datetime(["2025-04-01", "2025-05-01", "2025-06-01"]),
            "n_snapshots": [2, 1, 2],
            "persondays_in_month_derived": [100.0, -10.0, 30.0],
            "Persondays_of_Central_Liability_so_far": [100.0, 90.0, 120.0],
            "Women_Persondays": [60.0, 55.0, 75.0],
            "Total_Households_Worked": [40.0, 42.0, 48.0],
            "flag_single_snapshot": [False, True, False],
            "flag_fytd_decrease_vs_prev_month": [False, True, False],
            "flag_pct_payments_invalid": [False, True, False],
            "flag_district_name_normalized": [False, False, True],
        }
    )


def synthetic_cea_state() -> pd.DataFrame:
    """Tiny labelled CEA state-energy fixture exercising shortfall, surplus and a non-state row."""
    return pd.DataFrame(
        {
            "source_row_id": [1, 2, 3],
            "period_month": pd.to_datetime(["2022-01-01", "2022-02-01", "2022-03-01"]),
            "state_name": ["SYNTHETIC STATE", "SYNTHETIC STATE", "SYNTHETIC ENTITY"],
            "state_code": [5.0, 5.0, float("nan")],
            "energy_requirement_mu": [1000.0, 1000.0, 500.0],
            "energy_availability_mu": [990.0, 1010.0, 500.0],
        }
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/heat.duckdb")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--fixture-dir", default="data/fixtures")
    ap.add_argument(
        "--mgnrega-csv",
        help="Optional supplied district-month CSV; otherwise load a labelled synthetic fixture",
    )
    args = ap.parse_args()
    write_fixture(args.fixture_dir, args.seed)
    con = connect(args.db)
    if args.mgnrega_csv:
        existing = con.execute(
            "select count(*) from information_schema.tables "
            "where table_schema = 'raw' and table_name = ?",
            [MGNREGA_DISTRICT_MONTH_TABLE],
        ).fetchone()[0]
        if existing:
            con.close()
            raise FileExistsError(
                f"Refusing to replace existing raw.{MGNREGA_DISTRICT_MONTH_TABLE} table; "
                "use a new DuckDB output path"
            )
    n_p = load_plfs_person(con, Path(args.fixture_dir) / "SYN_CPERV1.txt", LAYOUT_PATH)
    n_w = load_power(con, synthetic_power_grid())
    # Official-shaped synthetic person table (labelled synthetic; string source fields),
    # so the clean/mart 2025 models build green without real microdata.
    n_o = replace_table(con, PLFS_2025_CSV_TABLE, generate_official(seed=args.seed)[0])
    n_c = replace_table(con, "cea_energy_requirement_availability", synthetic_cea_state())
    if args.mgnrega_csv:
        n_m = load_mgnrega_district_month_csv(con, args.mgnrega_csv)
    else:
        n_m = replace_table(con, MGNREGA_DISTRICT_MONTH_TABLE, synthetic_mgnrega_district_month())
    con.close()
    print(
        f"loaded raw.plfs_person={n_p} raw.power_daily_cell={n_w} "
        f"raw.{PLFS_2025_CSV_TABLE}={n_o} raw.cea_energy_requirement_availability={n_c} "
        f"raw.{MGNREGA_DISTRICT_MONTH_TABLE}={n_m} into {args.db}"
    )


if __name__ == "__main__":
    main()
