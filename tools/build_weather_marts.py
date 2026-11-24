"""Build population-weighted state climate marts from the consolidated power DuckDB.

1. Area-weighted cell->state population weights (geo.population_weights.build_state_weights),
   which intersect each POWER cell box with the state polygons and exact-extract the
   WorldPop population in each overlap (replaces the earlier centroid assignment).
2. Population-weighted daily weather per state (2015-2025).
3. State-year heat-day / warm-night (>=25 C sensitivity) / mean-Tmax indicators.

Outputs in `data/power_analytics.duckdb`: geo.cell_state_weight, geo.state_population,
mart.weather_state_daily, mart.heat_state_year.

Usage: .venv/bin/python -m tools.build_weather_marts
"""

from __future__ import annotations

import duckdb

from analysis.heat import heat_index_c
from analysis.weather import state_year_indicators
from geo.population_weights import build_state_weights, store_state_weights

POWER_DB = "data/power_analytics.duckdb"


def build() -> None:
    weights, state_pop = build_state_weights()
    store_state_weights(weights, state_pop)
    n_states = int(state_pop["state"].nunique())
    print(f"area-weighted cell->state rows: {len(weights)} across {n_states} states")

    con = duckdb.connect(POWER_DB)
    try:
        con.execute("create schema if not exists mart")
        con.execute("""
            create or replace table mart.weather_state_daily as
            with clean as (
                select cell_id, obs_date,
                    case when t2m_max = -999 then null else t2m_max end as tmax_c,
                    case when t2m_min = -999 then null else t2m_min end as tmin_c,
                    case when rh2m = -999 then null else rh2m end as rh_pct
                from raw.power_daily_cell
                where obs_date between date '2015-01-01' and date '2025-12-31'
            ),
            joined as (
                select c.*, w.state, w.population
                from clean c join geo.cell_state_weight w using (cell_id)
                where c.tmax_c is not null and c.tmin_c is not null and c.rh_pct is not null
            )
            select state, obs_date,
                sum(population * tmax_c) / sum(population) as tmax_c,
                sum(population * tmin_c) / sum(population) as tmin_c,
                sum(population * rh_pct) / sum(population) as rh_pct
            from joined group by state, obs_date
        """)
        daily = con.execute("select * from mart.weather_state_daily order by state, obs_date").df()
    finally:
        con.close()

    daily["heat_index_c"] = heat_index_c(daily["tmax_c"].to_numpy(), daily["rh_pct"].to_numpy())
    ind = state_year_indicators(daily, warm_night_threshold=25.0)

    con = duckdb.connect(POWER_DB)
    try:
        con.register("_daily", daily)
        con.execute("create or replace table mart.weather_state_daily as select * from _daily")
        con.unregister("_daily")
        con.register("_ind", ind)
        con.execute("create or replace table mart.heat_state_year as select * from _ind")
        con.unregister("_ind")
    finally:
        con.close()
    print("wrote mart.weather_state_daily and mart.heat_state_year")
    print(ind.sort_values("heat_days", ascending=False).head(10).to_string(index=False))


if __name__ == "__main__":
    build()
