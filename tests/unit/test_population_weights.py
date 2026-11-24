"""WorldPop population-weight pipeline: geometry + real-data feasibility (gated)."""

import pandas as pd
import pytest

gp = pytest.importorskip("geopandas")
pytest.importorskip("exactextract")

from geo.population_weights import (  # noqa: E402
    build_district_weights,
    build_state_weights,
    build_weights,
    cell_boxes,
    district_to_state_map,
    load_power_cells,
)


def test_cell_boxes_geometry():
    cells = pd.DataFrame({"cell_id": ["c0", "c1"], "lat": [20.0, 20.5], "lon": [78.0, 78.625]})
    boxes = cell_boxes(cells)
    assert len(boxes) == 2
    b = boxes.iloc[0].geometry
    assert b.bounds == (78.0 - 0.3125, 20.0 - 0.25, 78.0 + 0.3125, 20.0 + 0.25)


def _raw_present() -> bool:
    import os

    return os.path.exists("data/raw/worldpop/ind_ppp_2020_constrained.tif") and os.path.exists(
        "data/power_analytics.duckdb"
    )


@pytest.mark.skipif(not _raw_present(), reason="WorldPop raster / power DB not present")
def test_real_population_feasibility():
    cells = load_power_cells()
    assert len(cells) > 3000
    assigned, district = build_weights()
    total = float(assigned["population"].sum())
    assert 1.2e9 < total < 1.6e9  # ~ India 2020 constrained population
    assert {"cell_id", "population", "shapeName", "coverage"} <= set(assigned.columns)
    # District totals sum to the cell totals (assigned + unassigned).
    assert district["population"].sum() == pytest.approx(total)


def test_district_to_state_resolution():
    smap = district_to_state_map()
    # exact LGD key
    assert smap.get("Pune") == "Maharashtra"
    # documented rename
    assert smap.get("Mysore") == "Karnataka"
    # curated overrides (rename / spelling / generic Sikkim names)
    assert smap.get("Hoshangabad") == "Madhya Pradesh"
    assert smap.get("Gurgaon") == "Haryana"
    assert smap.get("Kadapa(YSR)") == "Andhra Pradesh"
    assert smap.get("Morigaon") == "Assam"
    assert smap.get("North District") == "Sikkim"
    # placeholder is not assigned a state
    assert smap.get("DATA NOT AVAILABLE") is None or pd.isna(smap.get("DATA NOT AVAILABLE"))


@pytest.mark.skipif(not _raw_present(), reason="WorldPop raster / power DB not present")
def test_area_weighted_state_weights():
    weights, state_pop = build_state_weights()
    total = float(state_pop["population"].sum())
    # area-weighted state total tracks the district total (~1.41B), not the centroid
    # undercount (~1.29B), and no state is left with zero population.
    assert 1.35e9 < total < 1.5e9
    assert set(state_pop["state"]) >= {"Delhi", "Goa", "Chandigarh", "Sikkim"}


@pytest.mark.skipif(not _raw_present(), reason="WorldPop raster / power DB not present")
def test_area_weighted_district_weights_reconcile_with_state():
    _, state_pop = build_state_weights()
    weights, district_pop = build_district_weights()
    # district and state totals reconcile (same underlying raster partition)
    assert district_pop["population"].sum() == pytest.approx(
        state_pop["population"].sum(), rel=0.01
    )
    assert set(district_pop.columns) >= {"shapeName", "shapeID", "population", "n_cells"}
