"""Build public district-map assets from the local geoBoundaries and index inputs.

The boundary files contain geometry only. District estimates are written separately
so the ODbL boundary database is not combined with PLFS-derived measures at rest.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import duckdb
import geopandas as gpd
from shapely.geometry import mapping
from shapely.geometry.base import BaseGeometry
from shapely.ops import unary_union

from geo.population_weights import POWER_DB
from tools.build_district_index import _join_name
from tools.build_state_index import state_key

ROOT = Path(__file__).resolve().parents[1]
BOUNDARY_SOURCE = ROOT / "data/raw/geoboundaries/IND_ADM2_2021/geoBoundaries-IND-ADM2.geojson"
STATE_SOURCE = ROOT / "web/public/data/india_district_states.json"
BOUNDARY_OUT = ROOT / "web/public/data/india_districts.json"
STATE_OUT = ROOT / "web/public/data/india_district_states.json"
VALUES_OUT = ROOT / "web/public/data/district_snapshot.json"
SIMPLIFY_DEGREES = 0.001


def _district_key(state: str, district: str) -> str:
    return f"{state_key(state)}:{_join_name(district)}"


def _write_geojson(path: Path, name: str, features: list[dict]) -> None:
    collection = {
        "type": "FeatureCollection",
        "name": name,
        "attribution": (
            "geoBoundaries (William & Mary geoLab); source: Pathways Data Pvt. Ltd., LGDirectory"
        ),
        "license": "Open Data Commons Open Database License 1.0 (ODbL)",
        "features": features,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(collection, separators=(",", ":")), encoding="utf-8")


def main() -> None:
    if not BOUNDARY_SOURCE.exists():
        raise FileNotFoundError(f"District boundary source not found: {BOUNDARY_SOURCE}")

    districts = gpd.read_file(BOUNDARY_SOURCE)
    if districts.crs is None:
        raise ValueError("District boundary source has no CRS")
    districts = districts.to_crs("EPSG:4326")
    states = gpd.read_file(STATE_SOURCE).to_crs("EPSG:4326")[["state", "geometry"]]

    def find_state(geometry: BaseGeometry) -> str | None:
        point = geometry.representative_point()
        matches = states.loc[states.geometry.covers(point), "state"]
        if len(matches) != 1:
            return None
        return str(matches.iloc[0])

    districts["state"] = districts.geometry.map(find_state)
    districts = districts[districts["state"].notna()].copy()

    district_features: list[dict] = []
    state_geometries: dict[str, list] = {}
    for row in districts.itertuples(index=False):
        state = row.state
        name = row.shapeName
        state_geometries.setdefault(state, []).append(row.geometry)
        if name.strip().upper() == "DATA NOT AVAILABLE":
            # Keep the source polygon visible as a neutral, non-interactive
            # shape so its outline does not enclose a hole in the map. It is
            # deliberately excluded from district counts and estimates.
            geom = row.geometry.simplify(SIMPLIFY_DEGREES, preserve_topology=True)
            district_features.append(
                {
                    "type": "Feature",
                    "properties": {
                        "district": "Unmapped region",
                        "state": state,
                        "state_key": state_key(state),
                        "district_key": f"{state_key(state)}:UNMAPPEDREGION",
                        "display_only": True,
                    },
                    "geometry": mapping(geom),
                }
            )
            continue
        geom = row.geometry.simplify(SIMPLIFY_DEGREES, preserve_topology=True)
        key = _district_key(state, name)
        district_features.append(
            {
                "type": "Feature",
                "properties": {
                    "district": name,
                    "state": state,
                    "state_key": state_key(state),
                    "district_key": key,
                },
                "geometry": mapping(geom),
            }
        )

    state_features = []
    for state, geometries in sorted(state_geometries.items()):
        outline = unary_union(geometries).simplify(SIMPLIFY_DEGREES, preserve_topology=True)
        state_features.append(
            {
                "type": "Feature",
                "properties": {"state": state, "state_key": state_key(state)},
                "geometry": mapping(outline),
            }
        )

    con = duckdb.connect(str(POWER_DB), read_only=True)
    try:
        data = con.execute("""
            select district, state, E_A as exposure, S_A as sensitivity,
                   lfpr, heat_days, warm_nights
            from mart.heat_vulnerability_district
        """).df()
    finally:
        con.close()

    values = {}
    for row in data.itertuples(index=False):
        values[_district_key(row.state, row.district)] = {
            "district": row.district,
            "state": row.state,
            "exposure": float(row.exposure),
            "sensitivity": float(row.sensitivity),
            "lfpr": float(row.lfpr) if row.lfpr is not None else None,
            "heat_days": float(row.heat_days) if row.heat_days is not None else None,
            "warm_nights": float(row.warm_nights) if row.warm_nights is not None else None,
        }

    _write_geojson(BOUNDARY_OUT, "India district boundaries (ADM2)", district_features)
    _write_geojson(STATE_OUT, "India state outlines dissolved from ADM2", state_features)
    VALUES_OUT.write_text(
        json.dumps({"generated_on": date.today().isoformat(), "districts": values}, indent=2),
        encoding="utf-8",
    )
    matched = sum(
        row.shapeName.strip().upper() != "DATA NOT AVAILABLE"
        and _district_key(row.state, row.shapeName) in values
        for row in districts.itertuples(index=False)
    )
    print(
        f"wrote {len(district_features)} district geometries, {len(state_features)} "
        f"state outlines, {matched}/{len(district_features)} matched district estimates"
    )
    for path in (BOUNDARY_OUT, STATE_OUT, VALUES_OUT):
        print(f"{path.relative_to(ROOT)}: {path.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
