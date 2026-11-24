"""Generate a clearly illustrative demo snapshot (not the dashboard data).

Real climate indicators (heat days / warm nights from mart.heat_state_year) are labelled
as such; the vulnerability-index components and composite are clearly labelled ILLUSTRATIVE
(placeholder) because the composite index mart is not yet validated.

Usage: .venv/bin/python -m tools.generate_snapshot

The real dashboard snapshot is written by `tools.build_state_index`. This demo helper writes
to a separate filename so random placeholder components cannot overwrite real dashboard data.
"""

from __future__ import annotations

import json
from datetime import date

import duckdb
import numpy as np

from geo.population_weights import POWER_DB

STATES_GEOJSON = "web/public/data/india_district_states.json"
OUT = "web/public/data/snapshot.illustrative.json"


def _state_names() -> list[str]:
    d = json.load(open(STATES_GEOJSON))
    return [f["properties"]["state"] for f in d["features"]]


def _real_climate() -> dict[str, dict]:
    con = duckdb.connect(str(POWER_DB), read_only=True)
    try:
        rows = con.execute("""
            select state, year, heat_days, warm_nights, mean_tmax_c
            from mart.heat_state_year
        """).fetchall()
    finally:
        con.close()
    by_state: dict[str, dict] = {}
    for state, year, heat_days, warm_nights, mean_tmax in rows:
        by_state.setdefault(state, {"trend": [], "annual": {}})
        by_state[state]["trend"].append(
            {"year": int(year), "heat_days": int(heat_days), "warm_nights": int(warm_nights)}
        )
        by_state[state]["annual"][int(year)] = round(float(mean_tmax), 1)
    return by_state


def main() -> None:
    names = _state_names()
    climate = _real_climate()
    rng = np.random.default_rng(7)

    states = []
    for i, name in enumerate(sorted(names)):
        c = climate.get(name, {})
        # ILLUSTRATIVE index components (placeholder; composite mart not validated).
        exposure = round(float(rng.uniform(0.2, 0.9)), 3)
        sensitivity = round(float(rng.uniform(0.2, 0.9)), 3)
        adaptive = round(float(rng.uniform(0.2, 0.9)), 3)
        composite = round((exposure * sensitivity * (1 - adaptive)) ** (1 / 3), 3)
        states.append(
            {
                "code": f"S{i:02d}",
                "name": name,
                "exposure": exposure,
                "sensitivity": sensitivity,
                "adaptive_capacity": adaptive,
                "composite": composite,
                "index_label": "illustrative",
                "heat_trend": c.get("trend", []),
                "max_annual_tmax_c": max(c.get("annual", {}).values(), default=None),
            }
        )

    states.sort(key=lambda s: s["composite"], reverse=True)
    for i, s in enumerate(states, 1):
        s["rank"] = i

    snapshot = {
        "meta": {
            "version": 1,
            "generated_on": date.today().isoformat(),
            "illustrative": True,
            "note": (
                "Vulnerability-index components and composite are ILLUSTRATIVE "
                "placeholders; climate heat/warm-night counts are real (NASA POWER 2015-2025, "
                "25 degC warm-night sensitivity)."
            ),
        },
        "states": states,
        "claims": [],
    }
    json.dump(snapshot, open(OUT, "w"), indent=2)
    print(f"wrote {OUT} with {len(states)} states")


if __name__ == "__main__":
    main()
