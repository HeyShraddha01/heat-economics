"""Build area-weighted district climate marts (mart.heat_district_year).

1. Area-weighted cell->district population weights (geo.population_weights.build_district_weights).
2. Population-weighted daily weather per district (2015-2025).
3. District-year heat-day / warm-night (>=25 C sensitivity) / mean-Tmax indicators.

Note: the 0.5 deg POWER grid is coarser than many districts, so small districts inherit
the surrounding cells' weather (area-weighted); no values are fabricated.

Usage: .venv/bin/python -m tools.build_district_climate
"""

from __future__ import annotations

import duckdb

from analysis.heat import heat_index_c
from analysis.weather import population_weighted_daily, state_year_indicators
from geo.population_weights import POWER_DB, build_district_weights, store_district_weights


def build() -> None:
    weights, district_pop = build_district_weights()
    store_district_weights(weights, district_pop)
    n_dist = int(district_pop["shapeName"].nunique())
    print(f"area-weighted cell->district rows: {len(weights)} across {n_dist} districts")

    con = duckdb.connect(str(POWER_DB), read_only=True)
    try:
        cell_day = con.execute("""
            select cell_id, obs_date,
                case when t2m_max = -999 then null else t2m_max end as tmax_c,
                case when t2m_min = -999 then null else t2m_min end as tmin_c,
                case when rh2m = -999 then null else rh2m end as rh_pct
            from raw.power_daily_cell
            where obs_date between date '2015-01-01' and date '2025-12-31'
        """).df()
        cw = con.execute("select cell_id, shapeName, population from geo.cell_district_weight").df()
    finally:
        con.close()

    daily = population_weighted_daily(cell_day, cw, geo="shapeName")
    daily = daily.rename(columns={"shapeName": "state"})
    daily["heat_index_c"] = heat_index_c(daily["tmax_c"].to_numpy(), daily["rh_pct"].to_numpy())
    ind = state_year_indicators(daily, warm_night_threshold=25.0)
    ind = ind.rename(columns={"state": "district"})

    con = duckdb.connect(str(POWER_DB))
    try:
        con.execute("create schema if not exists mart")
        con.register("_ind", ind)
        con.execute("create or replace table mart.heat_district_year as select * from _ind")
        con.unregister("_ind")
        # coverage: districts with >=1 year of data
        covered = con.execute(
            "select count(distinct district) from mart.heat_district_year"
        ).fetchone()[0]
    finally:
        con.close()
    print(f"wrote mart.heat_district_year: {covered} districts with climate")
    print(ind.groupby("district")["heat_days"].count().describe().round(1).to_string())


if __name__ == "__main__":
    build()
