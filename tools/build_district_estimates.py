"""Build the district-level PLFS 2025 labour mart (design-valid districts only).

Restricted to districts where bstrm starts 'D' (the district is the basic stratum).
Outputs mart.plfs_district_estimates in the power DB with design-based SE, RSE and
suppression flags. Reference: analysis/state_estimates.compute_district_estimates.

Usage: .venv/bin/python -m tools.build_district_estimates
"""

from __future__ import annotations

from pathlib import Path

import duckdb

from analysis.state_estimates import compute_district_estimates
from geo.crosswalk import load_plfs_district_lookup
from geo.population_weights import POWER_DB

ROOT = Path(__file__).resolve().parents[1]
PERSON_CSV = ROOT / "data" / "raw" / "plfs" / "Data_in_CSV" / "cperv12025.csv"


def main() -> None:
    est = compute_district_estimates(PERSON_CSV)
    lookup = load_plfs_district_lookup()[["plfs_key", "st", "dc", "state_name", "district_name"]]
    out = est.merge(lookup, left_on="district_code", right_on="plfs_key", how="left")
    out = out.drop(columns=["plfs_key"])

    con = duckdb.connect(str(POWER_DB))
    try:
        con.execute("create schema if not exists mart")
        con.register("_d", out)
        con.execute("create or replace table mart.plfs_district_estimates as select * from _d")
        con.unregister("_d")
    finally:
        con.close()

    n_dist = out["district_code"].nunique()
    by_ind = (
        out.groupby("indicator")
        .agg(suppressed=("suppressed", "sum"), med_rse=("rse", "median"))
        .round(3)
    )
    print(f"wrote mart.plfs_district_estimates: {n_dist} districts, {len(out)} indicator rows")
    print(by_ind.to_string())


if __name__ == "__main__":
    main()
