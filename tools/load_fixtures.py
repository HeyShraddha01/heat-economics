"""Build data/heat.duckdb raw tables from synthetic fixtures (no network, no real microdata).

Usage: python -m tools.load_fixtures [--db data/heat.duckdb] [--seed 1]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from fixtures.synthetic_plfs import LAYOUT_PATH, write_fixture
from ingest.load_duckdb import connect, load_plfs_person, load_power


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
        }
    )
    df.loc[df.index[:5], ["t2m_max", "t2m_min", "rh2m"]] = -999.0
    return df


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/heat.duckdb")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--fixture-dir", default="data/fixtures")
    args = ap.parse_args()
    write_fixture(args.fixture_dir, args.seed)
    con = connect(args.db)
    n_p = load_plfs_person(con, Path(args.fixture_dir) / "SYN_CPERV1.txt", LAYOUT_PATH)
    n_w = load_power(con, synthetic_power_grid())
    con.close()
    print(f"loaded raw.plfs_person={n_p} raw.power_daily_cell={n_w} into {args.db}")


if __name__ == "__main__":
    main()
