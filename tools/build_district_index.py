"""Assemble the provisional district-level heat-vulnerability index.

Joins district labour (mart.plfs_district_estimates) with district climate
(mart.heat_district_year) on normalised district name; adaptive capacity is the
state-level CEA shortfall (no district electricity exists — documented). Two exposure
specifications are computed and retained:

  spec A (current): E = climate x outdoor_share, S = unpaid_helper_share
  spec B (D12):     E = climate, S = combined(outdoor_share, unpaid_helper_share)

Composite = (E x S x (1-AC))^(1/3), winsorised p2/p98 -> min-max, floor 0.01.
Suppressed labour districts (n<100 or RSE>25%) are excluded, not imputed.

Usage: .venv/bin/python -m tools.build_district_index
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from analysis.index import winsorized_minmax
from geo.crosswalk import normalize_name
from geo.population_weights import POWER_DB, district_to_state_map
from tools.build_state_index import electricity_means, state_key

ROOT = Path(__file__).resolve().parents[1]


def _norm(name: str) -> str:
    return normalize_name(name).replace(" ", "")


# geoBoundaries (old) -> LGD/PLFS (current) district-name renames, used to bridge the
# labour<->climate join. Kept here so the join is state-aware and rename-aware.
_DISTRICT_OLD_TO_NEW = {
    "MYSORE": "MYSURU",
    "BANGALORE": "BENGALURU URBAN",
    "BANGALORE RURAL": "BENGALURU RURAL",
    "TUMKUR": "TUMAKURU",
    "SHIMOGA": "SHIVAMOGGA",
    "CHAMARAJANAGAR": "CHAMARAJANAGARA",
    "CHIKMAGALUR": "CHIKKAMAGALURU",
    "BELGAUM": "BELAGAVI",
    "GULBARGA": "KALABURAGI",
    "BIJAPUR": "VIJAYAPURA",
    "BELLARY": "BALLARI",
    "FAIZABAD": "AYODHYA",
    "ALLAHABAD": "PRAYAGRAJ",
    "ANANTAPUR": "ANANTHAPURAMU",
    "HOSHANGABAD": "NARMADAPURAM",
    "GURGAON": "GURUGRAM",
    "MEWAT": "NUH",
    "JYOTIBA PHULE NAGAR": "AMROHA",
    "MAHAMAYA NAGAR": "HATHRAS",
    "KANSHIRAM NAGAR": "KASGANJ",
    "SANT RAVIDAS NAGAR BHADOHI": "BHADOHI",
    "OSMANABAD": "DHARASHIV",
    "BID": "BEED",
    "MUKTSAR": "SRI MUKTSAR SAHIB",
    "KORIYA": "KOREA",
    "BALODA BAZAR": "BALODABAZAR BHATAPARA",
    "DARJILING": "DARJEELING",
    "KOCH BIHAR": "COOCH BEHAR",
    "HAORA": "HAORA",
    "HUGLI": "HOOGHLY",
    "DOHAD": "DAHOD",
    "THE DANGS": "DANGS",
    "KODARMA": "KODERMA",
    "BADGAM": "BUDGAM",
    "SHUPIYAN": "SHOPIAN",
    "PUNCH": "POONCH",
    "UNOKOTI": "UNAKOTI",
    "SAIHA": "SIAHA",
    "SIPAHIJULA": "SEPAHIJALA",
    "CHITTAURGARH": "CHITTORGARH",
    "DHAULPUR": "DHOLPUR",
    "ARAVALI": "ARVALLI",
    "DEBAGARH": "DEOGARH",
    "BAUDH": "BOUDH",
    "FIROZPUR": "FEROZEPUR",
    "BARDDHAMAN": "PURBA BARDHAMAN",
    "PASHCHIMI SINGHBHUM": "WEST SINGHBHUM",
    "PURBI SINGHBHUM": "EAST SINGHBHUM",
    "NORTH TWENTY FOUR PARGANAS": "NORTH 24 PARGANAS",
    "SOUTH TWENTY FOUR PARGANAS": "SOUTH 24 PARGANAS",
    "KAMRUP METROPOLITAN": "KAMRUP METRO",
    "KARBI ANGLONG EAST": "EAST KARBI ANGLONG",
    "KARBI ANGLONG WEST": "WEST KARBI ANGLONG",
}


def _join_name(name: str) -> str:
    """Normalised, rename-bridged district name for the labour<->climate join."""
    key = _norm(name)
    return _DISTRICT_OLD_TO_NEW.get(key, key)


# Cross-state homonymous district names that cannot be safely joined by name alone
# (geoBoundaries has a feature with this name in more than one state). Excluded from the
# district index, not blended or force-matched.
_HOMONYM_DISTRICTS = {
    "BIJAPUR",
    "BILASPUR",
    "BALRAMPUR",
    "PRATAPGARH",
    "HAMIRPUR",
    "AURANGABAD",
    "RAIGARH",
}


# Normalise the rename-bridge keys/values (they were written with spaces for
# readability; _norm strips spaces, so both sides must be space-stripped to match).
_DISTRICT_OLD_TO_NEW = {_norm(k): _norm(v) for k, v in _DISTRICT_OLD_TO_NEW.items()}


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    con = duckdb.connect(str(POWER_DB), read_only=True)
    try:
        lab = con.execute("select * from mart.plfs_district_estimates").df()
        cli = con.execute("""
            select district,
                   avg(case when year between 2015 and 2025 then heat_days end) as heat_days,
                   avg(case when year between 2015 and 2025 then warm_nights end) as warm_nights
            from mart.heat_district_year group by district
        """).df()
    finally:
        con.close()
    return lab, cli, electricity_means()


def main() -> None:
    lab, cli, elec = load_inputs()

    # labour -> wide (one row per district), keep only non-suppressed shares
    labw = lab.pivot(index="district_name", columns="indicator", values="estimate")
    rse = lab.pivot(index="district_name", columns="indicator", values="rse")
    supp = lab.pivot(index="district_name", columns="indicator", values="suppressed")
    labw["suppressed_share"] = (supp["outdoor_share"] | supp["unpaid_helper_share"]).to_numpy()
    labw["outdoor_rse"] = rse["outdoor_share"].to_numpy()
    labw["unpaid_rse"] = rse["unpaid_helper_share"].to_numpy()
    labw = labw.reset_index()
    # state identity for the state-aware join (district_name -> state_name is 1:1 in the mart)
    name_to_state = dict(zip(lab["district_name"], lab["state_name"], strict=False))
    labw["state_name"] = labw["district_name"].map(name_to_state)
    labw["state_key"] = labw["state_name"].map(state_key)
    labw["key"] = labw["district_name"].map(_join_name)

    cli["state_key"] = cli["district"].map(district_to_state_map()).map(state_key)
    cli["key"] = cli["district"].map(_join_name)

    df = labw.merge(
        cli[["key", "state_key", "heat_days", "warm_nights"]],
        on=["state_key", "key"],
        how="inner",
        suffixes=("", "_cli"),
    )

    elec["state_key"] = elec["state_name"].map(state_key)
    df = df.merge(elec[["state_key", "shortfall_pct"]], on="state_key", how="left")

    # exclude suppressed-share districts
    df = df[~df["suppressed_share"]].copy()
    # exclude districts with no state-level electricity (consistent with the state index;
    # no imputation)
    df = df[df["shortfall_pct"].notna()].copy()
    # exclude cross-state homonymous district names (cannot be safely joined by name)
    df = df[~df["district_name"].map(_norm).isin(_HOMONYM_DISTRICTS)].copy()

    # --- spec A: E = climate x outdoor, S = unpaid ---
    heat_n = winsorized_minmax(df["heat_days"].to_numpy())
    warm_n = winsorized_minmax(df["warm_nights"].to_numpy())
    climate = 0.5 * heat_n + 0.5 * warm_n
    df["E_A"] = climate * df["outdoor_share"].to_numpy()
    df["S_A"] = winsorized_minmax(df["unpaid_helper_share"].to_numpy())
    df["energy_shortfall"] = winsorized_minmax(df["shortfall_pct"].to_numpy())
    df["adaptive_capacity"] = 1.0 - df["energy_shortfall"]
    capacity = np.clip(df["adaptive_capacity"].to_numpy(), 0.01, 1.0)
    comp_A = (np.clip(df["E_A"], 0.01, 1.0) * np.clip(df["S_A"], 0.01, 1.0) * capacity) ** (1 / 3)

    # --- spec B: E = climate, S = combined(outdoor, unpaid) ---
    df["E_B"] = climate
    labour_struct = winsorized_minmax(
        0.5 * winsorized_minmax(df["outdoor_share"].to_numpy())
        + 0.5 * winsorized_minmax(df["unpaid_helper_share"].to_numpy())
    )
    df["S_B"] = labour_struct
    comp_B = (np.clip(df["E_B"], 0.01, 1.0) * np.clip(df["S_B"], 0.01, 1.0) * capacity) ** (1 / 3)

    df["composite"] = comp_A
    df["composite_spec_B"] = comp_B
    df = df.sort_values("composite", ascending=False).reset_index(drop=True)
    df.insert(0, "rank", np.arange(1, len(df) + 1))
    df = df.rename(columns={"district_name": "district", "state_name": "state"})

    cols = [
        "rank",
        "district",
        "state",
        "composite",
        "composite_spec_B",
        "E_A",
        "S_A",
        "E_B",
        "S_B",
        "adaptive_capacity",
        "energy_shortfall",
        "outdoor_share",
        "unpaid_helper_share",
        "lfpr",
        "heat_days",
        "warm_nights",
        "outdoor_rse",
        "unpaid_rse",
    ]
    out = df[cols].copy()

    con = duckdb.connect(str(POWER_DB))
    try:
        con.execute("create schema if not exists mart")
        con.register("_d", out)
        con.execute("create or replace table mart.heat_vulnerability_district as select * from _d")
        con.unregister("_d")
    finally:
        con.close()

    n_all = labw["key"].nunique()
    n_joined = labw.merge(cli[["key", "state_key"]], on=["state_key", "key"], how="inner")[
        "key"
    ].nunique()
    print(
        f"district index: {len(out)} rows (labour districts {n_all}, "
        f"climate-joined {n_joined}, after suppression {len(out)})"
    )
    print(
        out[["rank", "district", "state", "composite", "composite_spec_B"]]
        .head(12)
        .round(3)
        .to_string(index=False)
    )
    # spec A vs B rank agreement
    from scipy.stats import spearmanr

    rho = spearmanr(out["composite"], out["composite_spec_B"])[0]
    print(f"Spearman(spec A, spec B) = {rho:.3f}")


if __name__ == "__main__":
    main()
