"""Fit daily electricity-demand temperature hinge models (Module A, thesis Section 5.4).

Models ``demand = a + b * max(T - tau, 0)`` across ``tau in [18.0, 34.0]`` in 0.5 degC
steps using ``analysis.climate.threshold_model``. When run as a CLI against a local
``data/power_analytics.duckdb``, reads ``raw.grid_india_psp_daily`` and
``mart.weather_state_daily``, falls back to regional evening-peak aggregation where state
evening-peak series are unavailable, and writes ``mart.grid_demand_threshold``.

Exits gracefully with an explanatory note when ``data/power_analytics.duckdb`` is absent.

Usage: .venv/bin/python -m tools.build_grid_analysis
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd

from analysis.climate import threshold_model
from geo.crosswalk import normalize_name

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_POWER_DB = ROOT / "data" / "power_analytics.duckdb"
TAU_GRID_HALF_DEG = np.arange(18.0, 34.5, 0.5)
MIN_DAYS = 30
MAX_SCATTER_POINTS = 60

DEFAULT_BASIS_NOTE = (
    "Hinge threshold model demand = a + b * max(T - tau, 0) fitted over tau in 18.0..34.0 degC "
    "(0.5 degC steps) for geographies with >= 30 matched daily observations. Descriptive "
    "co-movement only; not causal."
)

# Standard CEA / Grid-India regional membership for fallback regional evening-peak weather.
REGION_STATES: dict[str, set[str]] = {
    "NR": {
        "CHANDIGARH",
        "DELHI",
        "HARYANA",
        "HIMACHAL PRADESH",
        "JAMMU AND KASHMIR",
        "LADAKH",
        "PUNJAB",
        "RAJASTHAN",
        "UTTAR PRADESH",
        "UTTARAKHAND",
    },
    "WR": {
        "CHHATTISGARH",
        "DADRA AND NAGAR HAVELI AND DAMAN AND DIU",
        "GOA",
        "GUJARAT",
        "MADHYA PRADESH",
        "MAHARASHTRA",
    },
    "SR": {
        "ANDHRA PRADESH",
        "KARNATAKA",
        "KERALA",
        "PUDUCHERRY",
        "TAMIL NADU",
        "TELANGANA",
    },
    "ER": {
        "BIHAR",
        "JHARKHAND",
        "ODISHA",
        "SIKKIM",
        "WEST BENGAL",
    },
    "NER": {
        "ARUNACHAL PRADESH",
        "ASSAM",
        "MANIPUR",
        "MEGHALAYA",
        "MIZORAM",
        "NAGALAND",
        "TRIPURA",
    },
}


def _downsample_points(
    temps: np.ndarray,
    demands: np.ndarray,
    *,
    max_points: int = MAX_SCATTER_POINTS,
    seed: int = 0,
) -> list[dict[str, float]]:
    n = len(temps)
    if n <= max_points:
        indices = np.arange(n)
    else:
        rng = np.random.default_rng(seed)
        indices = rng.choice(n, size=max_points, replace=False)
    order = indices[np.argsort(temps[indices])]
    return [
        {"temp_c": round(float(temps[i]), 2), "demand_mw": round(float(demands[i]), 2)}
        for i in order
    ]


def fit_demand_thresholds(
    daily_df: pd.DataFrame,
    temp_col: str = "tmax_c",
    demand_col: str = "demand_mw",
    geo_col: str = "geo",
    taus: np.ndarray | None = None,
) -> list[dict[str, Any]]:
    """Fit piecewise-linear demand-temperature hinge models per geography (n_days >= 30)."""
    required = {temp_col, demand_col, geo_col}
    missing = sorted(required - set(daily_df.columns))
    if missing:
        raise ValueError(f"daily_df missing required columns: {missing}")

    tau_grid = np.asarray(taus if taus is not None else TAU_GRID_HALF_DEG, dtype=float)
    models: list[dict[str, Any]] = []

    geos = sorted(daily_df[geo_col].dropna().astype(str).unique())
    for geo in geos:
        sub = daily_df[daily_df[geo_col].astype(str) == geo]
        t_series = pd.to_numeric(sub[temp_col], errors="coerce")
        d_series = pd.to_numeric(sub[demand_col], errors="coerce")
        valid_mask = t_series.notna() & d_series.notna()
        t = t_series[valid_mask].to_numpy(dtype=float)
        d = d_series[valid_mask].to_numpy(dtype=float)
        if len(t) < MIN_DAYS:
            continue

        fit = threshold_model(t, d, taus=tau_grid)
        ss_tot = float(np.sum((d - np.mean(d)) ** 2))
        r_squared = 1.0 - (fit["rss"] / ss_tot) if ss_tot > 0 else 0.0

        models.append(
            {
                "geo": geo,
                "temp_col": temp_col,
                "demand_col": demand_col,
                "tau_c": round(float(fit["tau"]), 2),
                "slope_mw_per_c": round(float(fit["slope"]), 4),
                "intercept_mw": round(float(fit["intercept"]), 4),
                "r_squared": round(float(r_squared), 6),
                "n_days": int(len(t)),
                "points": _downsample_points(t, d, max_points=MAX_SCATTER_POINTS, seed=0),
            }
        )
    return models


def build_grid_analysis_payload(
    models: list[dict[str, Any]],
    basis_note: str = DEFAULT_BASIS_NOTE,
    cea_reconciliation: dict[str, Any] | None = None,
    status: str | None = None,
) -> dict[str, Any]:
    """Assemble the canonical ``grid_analysis`` JSON payload."""
    resolved_status = status or ("ready" if models else "unavailable_local_data")
    reconciliation = cea_reconciliation or {
        "status": "not_run",
        "note": (
            "Grid-India monthly energy reconciliation against CEA reports requires local "
            "data/power_analytics.duckdb."
        ),
    }
    return {
        "status": resolved_status,
        "note": basis_note,
        "cea_reconciliation": reconciliation,
        "models": models,
    }


def _norm_geo(name: str) -> str:
    return normalize_name(name).replace(" ", "")


def _state_to_region_code(state_name: str) -> str | None:
    norm = normalize_name(state_name)
    for code, members in REGION_STATES.items():
        if norm in members:
            return code
    return None


def _run_from_duckdb(power_db: Path, output_json: Path | None = None) -> dict[str, Any]:
    con = duckdb.connect(str(power_db))
    try:
        tables = {
            f"{s}.{t}"
            for s, t in con.execute(
                "select table_schema, table_name from information_schema.tables"
            ).fetchall()
        }
        if "raw.grid_india_psp_daily" not in tables or "mart.weather_state_daily" not in tables:
            raise LookupError(
                f"Expected raw.grid_india_psp_daily and mart.weather_state_daily in {power_db}."
            )

        grid = con.execute(
            """
            select obs_date, geography_scope, region_source_label, entity_source_label,
                   max_demand_met_day_mw, evening_peak_demand_met_mw
            from raw.grid_india_psp_daily
            where obs_date is not null
            """
        ).df()
        weather = con.execute(
            """
            select state, obs_date, tmax_c, tmin_c
            from mart.weather_state_daily
            """
        ).df()

        state_pop_df = (
            con.execute("select state, population from geo.state_population").df()
            if "geo.state_population" in tables
            else pd.DataFrame(columns=["state", "population"])
        )

        # 1. State-level daytime demand (max_demand_met_day_mw vs tmax_c)
        state_grid = grid[
            (grid["geography_scope"] == "source_entity") & grid["max_demand_met_day_mw"].notna()
        ].copy()
        state_grid["geo_key"] = state_grid["entity_source_label"].map(_norm_geo)
        weather["geo_key"] = weather["state"].map(_norm_geo)

        state_joined = state_grid.merge(
            weather[["geo_key", "state", "obs_date", "tmax_c", "tmin_c"]],
            on=["geo_key", "obs_date"],
            how="inner",
        )
        models = fit_demand_thresholds(
            state_joined,
            temp_col="tmax_c",
            demand_col="max_demand_met_day_mw",
            geo_col="state",
        )

        # 2. Evening-peak night sensitivity: state if available, else regional fallback
        state_night = state_joined[state_joined["evening_peak_demand_met_mw"].notna()]
        if len(state_night) >= MIN_DAYS:
            models.extend(
                fit_demand_thresholds(
                    state_night,
                    temp_col="tmin_c",
                    demand_col="evening_peak_demand_met_mw",
                    geo_col="state",
                )
            )
        else:
            reg_grid = grid[
                (grid["geography_scope"] == "region") & grid["evening_peak_demand_met_mw"].notna()
            ].copy()
            if not reg_grid.empty:
                weather_reg = weather.copy()
                weather_reg["region_code"] = weather_reg["state"].map(_state_to_region_code)
                weather_reg = weather_reg[weather_reg["region_code"].notna()].copy()
                if not state_pop_df.empty:
                    weather_reg = weather_reg.merge(state_pop_df, on="state", how="left")
                    weather_reg["population"] = weather_reg["population"].fillna(1.0)
                else:
                    weather_reg["population"] = 1.0
                weather_reg["w_tmin"] = weather_reg["tmin_c"] * weather_reg["population"]
                reg_weather = weather_reg.groupby(["region_code", "obs_date"], as_index=False).agg(
                    w_tmin=("w_tmin", "sum"), pop=("population", "sum")
                )
                reg_weather["tmin_c"] = reg_weather["w_tmin"] / reg_weather["pop"]

                reg_grid["region_code"] = (
                    reg_grid["entity_source_label"].astype(str).str.strip().str.upper()
                )
                reg_joined = reg_grid.merge(
                    reg_weather[["region_code", "obs_date", "tmin_c"]],
                    on=["region_code", "obs_date"],
                    how="inner",
                )
                models.extend(
                    fit_demand_thresholds(
                        reg_joined,
                        temp_col="tmin_c",
                        demand_col="evening_peak_demand_met_mw",
                        geo_col="region_code",
                    )
                )

        # Persist flat table to mart.grid_demand_threshold
        flat_rows = [
            {
                "geo": m["geo"],
                "temp_col": m["temp_col"],
                "demand_col": m["demand_col"],
                "tau_c": m["tau_c"],
                "slope_mw_per_c": m["slope_mw_per_c"],
                "intercept_mw": m["intercept_mw"],
                "r_squared": m["r_squared"],
                "n_days": m["n_days"],
                "points_json": json.dumps(m["points"]),
            }
            for m in models
        ]
        out_df = pd.DataFrame(
            flat_rows,
            columns=[
                "geo",
                "temp_col",
                "demand_col",
                "tau_c",
                "slope_mw_per_c",
                "intercept_mw",
                "r_squared",
                "n_days",
                "points_json",
            ],
        )
        con.execute("create schema if not exists mart")
        con.register("_grid_thresh", out_df)
        con.execute(
            "create or replace table mart.grid_demand_threshold as select * from _grid_thresh"
        )
        con.unregister("_grid_thresh")
    finally:
        con.close()

    payload = build_grid_analysis_payload(models)
    if output_json is not None:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fit daily grid demand-temperature hinge models (Module A)."
    )
    parser.add_argument(
        "--power-db",
        type=Path,
        default=DEFAULT_POWER_DB,
        help="Path to local power_analytics.duckdb.",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=None,
        help="Optional path to write the grid_analysis JSON payload.",
    )
    args = parser.parse_args(argv)

    if not args.power_db.is_file():
        print(
            f"Power analytics database not found at {args.power_db}; "
            "skipping mart.grid_demand_threshold build (local DuckDB files are excluded from "
            "handoff archives).",
            file=sys.stderr,
        )
        if args.output_json is not None:
            payload = build_grid_analysis_payload([], status="unavailable_local_data")
            args.output_json.parent.mkdir(parents=True, exist_ok=True)
            args.output_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        return 0

    try:
        payload = _run_from_duckdb(args.power_db, output_json=args.output_json)
    except LookupError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(f"wrote mart.grid_demand_threshold ({len(payload['models'])} geography models)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
