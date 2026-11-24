"""Population-weighted climate aggregation and indicators (Module A).

Reference implementations for the weather marts. Cell-day weather is aggregated to a
geography (state) by population weight, then heat-day / warm-night / trend indicators
are computed. The dbt marts and any SQL must match these.

Definitions follow docs/thesis_outline.md 5.3 and analysis/climate.py:
heat day = HI >= 41 degC; warm night = Tmin >= baseline 90th percentile (or 25 degC).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from analysis.climate import climatological_percentile, count_heat_days, count_warm_nights


def population_weighted_daily(
    cell_day: pd.DataFrame,
    cell_weight: pd.DataFrame,
    geo: str = "state",
) -> pd.DataFrame:
    """Population-weighted mean of daily weather over a geography.

    `cell_day` has cell_id, obs_date, tmax_c, tmin_c, rh_pct[, heat_index_c].
    `cell_weight` has cell_id, population, and the `geo` grouping column.
    Returns one row per (geo, obs_date) with weighted means.
    """
    df = cell_day.merge(cell_weight, on="cell_id", how="inner")
    w = df["population"]
    wsum = df.groupby([geo, "obs_date"])["population"].transform("sum")
    df["_w"] = w / wsum
    cols = [c for c in ["tmax_c", "tmin_c", "rh_pct", "heat_index_c"] if c in df.columns]
    out = df.assign(**{c: df[c] * df["_w"] for c in cols})
    agg = out.groupby([geo, "obs_date"], as_index=False).agg(**{c: (c, "sum") for c in cols})
    return agg


def state_year_indicators(
    state_daily: pd.DataFrame,
    baseline: pd.DataFrame | None = None,
    warm_night_threshold: float | None = None,
) -> pd.DataFrame:
    """Heat-day and warm-night counts per state-year.

    `state_daily` has state, obs_date, tmax_c, tmin_c, heat_index_c.
    `baseline` optionally gives a per-state warm-night threshold (90th pct of a
    climatology); otherwise a single `warm_night_threshold` (e.g. 25 degC) is used.
    """
    df = state_daily.copy()
    df["year"] = pd.to_datetime(df["obs_date"]).dt.year
    rows = []
    for (state, year), g in df.groupby(["state", "year"]):
        hi = g["heat_index_c"].to_numpy(float)
        tmin = g["tmin_c"].to_numpy(float)
        if baseline is not None:
            thr = float(baseline.loc[baseline["state"] == state, "warm_night_threshold"].iloc[0])
        else:
            thr = warm_night_threshold
        rows.append(
            {
                "state": state,
                "year": year,
                "heat_days": count_heat_days(hi),
                "warm_nights": count_warm_nights(tmin, thr),
                "mean_tmax_c": float(np.nanmean(g["tmax_c"].to_numpy(float))),
                "mean_tmin_c": float(np.nanmean(tmin)),
            }
        )
    return pd.DataFrame(rows)


def warm_night_baseline(state_daily: pd.DataFrame, years: tuple[int, int]) -> pd.DataFrame:
    """Per-state warm-night threshold = 90th percentile of daily Tmin over `years`."""
    df = state_daily.copy()
    df["year"] = pd.to_datetime(df["obs_date"]).dt.year
    base = df[(df["year"] >= years[0]) & (df["year"] <= years[1])]
    return (
        base.groupby("state")["tmin_c"]
        .apply(climatological_percentile)
        .reset_index(name="warm_night_threshold")
    )
