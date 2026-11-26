"""Build the provisional state-level heat-vulnerability index and the dashboard snapshot.

Assembles the three dimensions from real data:

  Exposure        E = climate x outdoor_share
  Sensitivity     S = unpaid_helper_share (women 15+)
  Adaptive cap.   AC = 1 - scaled energy shortfall (provisional proxy; see caveats)

Composite = max((E x S x (1-AC))^(1/3), 0.01), components winsorised at p2/p98 and
min-max 0-1 (working specification; see docs/research/decision_log.md D4-D7 and caveats).

Outputs: mart.heat_vulnerability_index in the power DB, and web/public/data/snapshot.json.
The public snapshot publishes provisional composite scores, ranks, 90% Dirichlet rank
intervals (1,000 draws, seed=0), and sensitivity specifications (Spec B climate-only E /
combined labour S, and No-AC E x S) with explicit provisional badges and caveats.

PROVISIONAL caveats (not final scientific validation):
  - AC uses the CEA state energy requirement-vs-availability shortfall (2020-2023), whose
    provenance/units are 'to_be_confirmed'; it measures grid adequacy, NOT cooling access.
  - Outdoor/informal work is treated as Exposure (thesis 5.5), not split from informality.
  - Warm nights use the 25 degC sensitivity variant, not the 1991-2020 climatological baseline.
  - State-level only; district estimates are not yet design-defensible everywhere.

Usage: .venv/bin/python -m tools.build_state_index
"""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from analysis.index import winsorized_minmax
from analysis.state_estimates import compute_state_estimates
from geo.crosswalk import normalize_name
from geo.population_weights import POWER_DB
from tools.refresh_snapshot import (
    DEFAULT_CLAIMS_CSV,
    enrich_state_records,
    load_grid_analysis,
    load_mgnrega_seasonality,
)

ROOT = Path(__file__).resolve().parents[1]
PLFS_STATE_LOOKUP = ROOT / "data" / "raw" / "plfs" / "Indian_States_and_UTs_CodeName.xlsx"
STATES_GEOJSON = ROOT / "web" / "public" / "data" / "india_district_states.json"
OUT_SNAPSHOT = ROOT / "web" / "public" / "data" / "snapshot.json"
MGNREGA_DB = ROOT / "data" / "mgnrega_fy2025_26.duckdb"


def state_key(name: str) -> str:
    return normalize_name(name).replace(" ", "").removeprefix("THE")


def plfs_state_names() -> dict[str, str]:
    df = pd.read_excel(PLFS_STATE_LOOKUP, header=None, skiprows=1, dtype=str)
    df[0] = df[0].str.zfill(2)
    return dict(zip(df[0], df[1], strict=False))


def climate_means() -> pd.DataFrame:
    con = duckdb.connect(str(POWER_DB), read_only=True)
    try:
        df = con.execute("""
            select state,
                   avg(case when year between 2015 and 2025 then heat_days end) as heat_days,
                   avg(case when year between 2015 and 2025 then warm_nights end) as warm_nights,
                   max(case when year between 2015 and 2025 then mean_tmax_c end)
                       as max_annual_tmax_c
            from mart.heat_state_year
            group by state
        """).df()
    finally:
        con.close()
    df["state_key"] = df["state"].map(state_key)
    return df


def electricity_means() -> pd.DataFrame:
    con = duckdb.connect(str(POWER_DB), read_only=True)
    try:
        df = con.execute("""
            select state_name, avg(shortfall_pct) as shortfall_pct
            from clean.clean_cea_energy_requirement_availability
            where entity_type = 'state'
            group by state_name
        """).df()
    finally:
        con.close()
    df["state_key"] = df["state_name"].map(state_key)
    return df


def labour_indicators() -> pd.DataFrame:
    est = compute_state_estimates(ROOT / "data" / "raw" / "plfs" / "Data_in_CSV" / "cperv12025.csv")
    wide = est.pivot(index="state_code", columns="indicator", values="estimate")
    rse = est.pivot(index="state_code", columns="indicator", values="rse")
    names = plfs_state_names()
    out = wide.reset_index()
    out["state_name"] = out["state_code"].map(names)
    out["state_key"] = out["state_name"].map(state_key)
    out["lfpr_rse"] = rse["lfpr"].reindex(wide.index).to_numpy()
    out["outdoor_rse"] = rse["outdoor_share"].reindex(wide.index).to_numpy()
    out["unpaid_rse"] = rse["unpaid_helper_share"].reindex(wide.index).to_numpy()
    if "lfpr_cws" in rse.columns:
        out["lfpr_cws_rse"] = rse["lfpr_cws"].reindex(wide.index).to_numpy()
    return out.rename(
        columns={
            "lfpr": "lfpr",
            "outdoor_share": "outdoor_share",
            "unpaid_helper_share": "unpaid_helper_share",
        }
    )


def build_index() -> pd.DataFrame:
    climate = climate_means()
    labour = labour_indicators()
    elec = electricity_means()

    df = climate.merge(labour, on="state_key", how="inner", suffixes=("", "_labour"))
    df = df.merge(elec[["state_key", "shortfall_pct"]], on="state_key", how="inner")

    # --- Exposure: climate (equal-weight heat days + warm nights) x outdoor share ---
    heat_n = winsorized_minmax(df["heat_days"].to_numpy())
    warm_n = winsorized_minmax(df["warm_nights"].to_numpy())
    climate = 0.5 * heat_n + 0.5 * warm_n
    df["exposure"] = climate * df["outdoor_share"].to_numpy()

    # --- Sensitivity: unpaid helper share ---
    df["sensitivity"] = winsorized_minmax(df["unpaid_helper_share"].to_numpy())

    # --- Adaptive capacity: energy shortfall % (higher shortfall -> lower capacity) ---
    df["energy_shortfall"] = winsorized_minmax(df["shortfall_pct"].to_numpy())
    df["adaptive_capacity"] = 1.0 - df["energy_shortfall"]

    # --- Composite: HVI = cube-root(E * S * (1 - AC)); floor the final score at 0.01 ---
    # Do not floor components individually: a zero normalized component is a valid minimum.
    capacity_risk = np.clip(1.0 - df["adaptive_capacity"].to_numpy(), 0.0, 1.0)
    comp = (
        np.clip(df["exposure"].to_numpy(), 0.0, 1.0)
        * np.clip(df["sensitivity"].to_numpy(), 0.0, 1.0)
        * capacity_risk
    )
    df["composite"] = np.maximum(comp ** (1.0 / 3.0), 0.01)

    # reliability: suppression n<100 or RSE>25% (state level: n is large, so caution only)
    df["reliability"] = np.where(
        (df["outdoor_rse"] > 0.25) | (df["unpaid_rse"] > 0.25) | (df["lfpr_rse"] > 0.25),
        "caution",
        "reliable",
    )

    df = df.sort_values("composite", ascending=False).reset_index(drop=True)
    df.insert(0, "rank", np.arange(1, len(df) + 1))
    return df


def write_snapshot(idx: pd.DataFrame) -> None:
    con = duckdb.connect(str(POWER_DB), read_only=True)
    try:
        heat_trend = con.execute("""
            select state, year, heat_days, warm_nights
            from mart.heat_state_year order by state, year
        """).df()
    finally:
        con.close()

    trend_by_state: dict[str, list] = {}
    for _, r in heat_trend.iterrows():
        trend_by_state.setdefault(r["state"], []).append(
            {
                "year": int(r["year"]),
                "heat_days": int(r["heat_days"]),
                "warm_nights": int(r["warm_nights"]),
            }
        )

    has_lfpr_cws = "lfpr_cws" in idx.columns
    states = []
    for _, r in idx.iterrows():
        rec: dict = {
            "code": str(r["state_code"]),
            "name": r["state"],
            # Keep small positive normalized exposure values visible in the dashboard snapshot.
            # Keep calculation precision in the public snapshot. UI formatting is separate;
            # rounding here can turn small positive normalized values into apparent zeros.
            "exposure": round(float(r["exposure"]), 6),
            # Preserve the full normalized value: sub-micro scores must not be rounded to 0.
            "sensitivity": float(r["sensitivity"]),
            "adaptive_capacity": round(float(r["adaptive_capacity"]), 6),
            "reliability": r["reliability"],
            "lfpr": round(float(r["lfpr"]), 6),
            "outdoor_share": round(float(r["outdoor_share"]), 6),
            "unpaid_helper_share": round(float(r["unpaid_helper_share"]), 6),
            "max_annual_tmax_c": round(float(r["max_annual_tmax_c"]), 2)
            if pd.notna(r["max_annual_tmax_c"])
            else None,
            "heat_trend": trend_by_state.get(r["state"], []),
        }
        if has_lfpr_cws and pd.notna(r["lfpr_cws"]):
            rec["lfpr_cws"] = round(float(r["lfpr_cws"]), 6)
        states.append(rec)

    grid_analysis = load_grid_analysis(POWER_DB)
    mgnrega_seasonality = load_mgnrega_seasonality(POWER_DB) or load_mgnrega_seasonality(MGNREGA_DB)
    snapshot = enrich_state_records(
        states=states,
        claims_csv=DEFAULT_CLAIMS_CSV,
        grid_analysis=grid_analysis,
        mgnrega_seasonality=mgnrega_seasonality,
    )

    enriched_by_code = {s["code"]: s for s in snapshot["states"]}
    idx_out = idx.copy()
    codes = idx_out["state_code"].astype(str)
    idx_out["spec_b_composite"] = codes.map(
        lambda c: enriched_by_code[c]["spec_b_composite"] if c in enriched_by_code else np.nan
    )
    idx_out["no_ac_composite"] = codes.map(
        lambda c: enriched_by_code[c]["no_ac_composite"] if c in enriched_by_code else np.nan
    )

    con = duckdb.connect(str(POWER_DB))
    try:
        con.execute("create schema if not exists mart")
        con.register("_idx", idx_out)
        con.execute("create or replace table mart.heat_vulnerability_index as select * from _idx")
        con.unregister("_idx")
    finally:
        con.close()

    OUT_SNAPSHOT.parent.mkdir(parents=True, exist_ok=True)
    OUT_SNAPSHOT.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
    print(f"wrote mart.heat_vulnerability_index and {OUT_SNAPSHOT} ({len(states)} states)")


def main() -> None:
    idx = build_index()
    print("coverage: states joined =", len(idx))
    print(
        idx[
            [
                "rank",
                "state",
                "composite",
                "exposure",
                "sensitivity",
                "adaptive_capacity",
                "reliability",
            ]
        ]
        .head(12)
        .round(3)
        .to_string(index=False)
    )
    write_snapshot(idx)


if __name__ == "__main__":
    main()
