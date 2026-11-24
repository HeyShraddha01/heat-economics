"""WorldPop 2020 population weights for NASA POWER grid cells and geoBoundaries districts.

Computes, for each POWER grid cell (0.5 deg lat x 0.625 deg lon), the WorldPop 2020
constrained population within its footprint, and assigns the cell to a district by
centroid point-in-polygon. Outputs are stored in the shared power DuckDB as
``geo.cell_district_weight`` and ``geo.district_population``, ready for the
population-weighted climate aggregation.

Known limitation (documented): the WorldPop raster latitude extent (<= 35.50 deg)
does not cover the northern districts (Jammu & Kashmir / Ladakh, geoBoundaries
top = 37.08 deg). Cells above that latitude have zero raster coverage and are
flagged rather than imputed.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import geopandas as gpd
import numpy as np
import pandas as pd
from exactextract import exact_extract
from rapidfuzz import fuzz, process
from shapely.geometry import box

from geo.crosswalk import load_lgd, normalize_name

ROOT = Path(__file__).resolve().parents[1]
POWER_DB = ROOT / "data" / "power_analytics.duckdb"
RASTER = ROOT / "data" / "raw" / "worldpop" / "ind_ppp_2020_constrained.tif"
BOUNDARIES = (
    ROOT / "data" / "raw" / "geoboundaries" / "IND_ADM2_2021" / "geoBoundaries-IND-ADM2.geojson"
)

CELL_LAT = 0.5  # degrees
CELL_LON = 0.625

# Documented district renames (geoBoundaries 2021 vs current LGD names). Keys and
# values are the output of normalize_name (punctuation removed, uppercase).
# Known limitation: "BIJAPUR" collides across states — geoBoundaries has a Bijapur in
# BOTH Chhattisgarh and Karnataka. Name-only resolution rewrites both to Vijayapura
# (Karnataka), so Chhattisgarh's Bijapur (~250k) is mis-assigned to Karnataka. This is
# the minimal-error choice (the alternative mis-assigns Karnataka's ~2.5M district);
# a geometry-based disambiguation is deferred. See geographic_coverage_report.md.
DISTRICT_RENAMES = {
    "MYSORE": "MYSURU",
    "BANGALORE": "BENGALURU URBAN",
    "TUMKUR": "TUMAKURU",
    "SHIMOGA": "SHIVAMOGGA",
    "CHAMARAJANAGAR": "CHAMARAJANAGARA",
    "CHIKMAGALUR": "CHIKKAMAGALURU",
    "BELGAUM": "BELAGAVI",
    "GULBARGA": "KALABURAGI",
    "BIJAPUR": "VIJAYAPURA",
    "BELLARY": "BALLARI",
}

# Curated, reviewed geoBoundaries district -> LGD state overrides for names that
# differ by rename, romanisation or generic naming (Sikkim) and cannot be resolved
# safely by fuzzy matching (which otherwise produces wrong states, e.g. Dohad->Dhanbad).
# Keys are normalize_name output; values are exact LGD state_name. A None value
# marks a placeholder feature to be dropped.
DISTRICT_STATE_OVERRIDES = {
    "AHMADABAD": "Gujarat",
    "AGAR": "Madhya Pradesh",
    "CHITTAURGARH": "Rajasthan",
    "ARAVALI": "Gujarat",
    "KODARMA": "Jharkhand",
    "UNOKOTI": "Tripura",
    "JANGAON": "Telangana",
    "YADADRI BHONGIRI": "Telangana",
    "CHHOTA UDAIPUR": "Gujarat",
    "KARBI ANGLONG EAST": "Assam",
    "DARJILING": "West Bengal",
    "KARBI ANGLONG WEST": "Assam",
    "BADGAM": "Jammu And Kashmir",
    "ANANTAPUR": "Andhra Pradesh",
    "FIROZPUR": "Punjab",
    "FAIZABAD": "Uttar Pradesh",
    "SHUPIYAN": "Jammu And Kashmir",
    "BATOD": "Gujarat",
    "SAIHA": "Mizoram",
    "SIPAHIJULA": "Tripura",
    "HAORA": "West Bengal",
    "BANGALORE RURAL": "Karnataka",
    "DEBAGARH": "Odisha",
    "BAUDH": "Odisha",
    "DHAULPUR": "Rajasthan",
    "SAHIBZADA AJIT SINGH NAGAR": "Punjab",
    "SUBARNAPUR": "Odisha",
    "KAMRUP METROPOLITAN": "Assam",
    "KOCH BIHAR": "West Bengal",
    "BID": "Maharashtra",
    "BHADRADRI": "Telangana",
    "KANSHIRAM NAGAR": "Uttar Pradesh",
    "PUNCH": "Jammu And Kashmir",
    "KORIYA": "Chhattisgarh",
    "BARDDHAMAN": "West Bengal",
    "JOGULAMBA": "Telangana",
    "THE DANGS": "Gujarat",
    "LAKSHADWEEP": "Lakshadweep",
    "ALLAHABAD": "Uttar Pradesh",
    "HOSHANGABAD": "Madhya Pradesh",
    "SOUTH TWENTY FOUR PARGANAS": "West Bengal",
    "NORTH TWENTY FOUR PARGANAS": "West Bengal",
    "PASHCHIMI SINGHBHUM": "Jharkhand",
    "PURBI SINGHBHUM": "Jharkhand",
    "MAHAMAYA NAGAR": "Uttar Pradesh",
    "DOHAD": "Gujarat",
    "GURGAON": "Haryana",
    "MEWAT": "Haryana",
    "BALODA BAZAR": "Chhattisgarh",
    "HUGLI": "West Bengal",
    "MUKTSAR": "Punjab",
    "OSMANABAD": "Maharashtra",
    "MEDCHAL": "Telangana",
    "JAYASHANKAR": "Telangana",
    "KOMARAM BHEEM": "Telangana",
    "SANT RAVIDAS NAGAR BHADOHI": "Uttar Pradesh",
    "JYOTIBA PHULE NAGAR": "Uttar Pradesh",
    "KADAPA YSR": "Andhra Pradesh",
    "MORIGAON": "Assam",
    # Sikkim uses generic district names in geoBoundaries.
    "NORTH DISTRICT": "Sikkim",
    "SOUTH DISTRICT": "Sikkim",
    "EAST DISTRICT": "Sikkim",
    "WEST DISTRICT": "Sikkim",
    # Placeholder feature present in the source file.
    "DATA NOT AVAILABLE": None,
}


def district_to_state_map(boundaries: Path | None = None) -> dict[str, str]:
    """Map each geoBoundaries ``shapeName`` to its LGD state name.

    Resolution order: curated override, documented rename, exact LGD district key,
    then a rapidfuzz fallback (threshold 88) for spelling variants. Districts that do
    not resolve are mapped to None and excluded by the caller.
    """
    lgd = load_lgd()
    state_lookup = dict(zip(lgd["district_key"], lgd["state_name"], strict=False))
    gdf = gpd.read_file(boundaries or BOUNDARIES)[["shapeName"]]

    def resolve(name: str) -> str | None:
        key = normalize_name(name)
        if key in DISTRICT_STATE_OVERRIDES:
            return DISTRICT_STATE_OVERRIDES[key]
        if key in DISTRICT_RENAMES and DISTRICT_RENAMES[key] in state_lookup:
            return state_lookup[DISTRICT_RENAMES[key]]
        if key in state_lookup:
            return state_lookup[key]
        match, score, _ = process.extractOne(key, list(state_lookup), scorer=fuzz.ratio)
        return state_lookup[match] if score >= 88 else None

    return dict(zip(gdf["shapeName"], gdf["shapeName"].map(resolve), strict=False))


def load_power_cells(db: Path | None = None) -> pd.DataFrame:
    con = duckdb.connect(str(db or POWER_DB), read_only=True)
    try:
        df = con.execute(
            "select distinct lat, lon from raw.power_daily_cell order by lat, lon"
        ).df()
    finally:
        con.close()
    df["cell_id"] = [f"{lat:.3f}_{lon:.3f}" for lat, lon in zip(df["lat"], df["lon"], strict=True)]
    return df


def cell_boxes(cells: pd.DataFrame) -> gpd.GeoDataFrame:
    geoms = [
        box(lon - CELL_LON / 2, lat - CELL_LAT / 2, lon + CELL_LON / 2, lat + CELL_LAT / 2)
        for lat, lon in zip(cells["lat"], cells["lon"], strict=True)
    ]
    return gpd.GeoDataFrame(
        {
            "cell_id": cells["cell_id"].to_numpy(),
            "lat": cells["lat"].to_numpy(),
            "lon": cells["lon"].to_numpy(),
        },
        geometry=geoms,
        crs="EPSG:4326",
    )


def raster_cell_population(cells: pd.DataFrame, raster: Path | None = None) -> np.ndarray:
    boxes = cell_boxes(cells)
    out = exact_extract(str(raster or RASTER), boxes, ["sum"], output="pandas")
    pop = out["sum"].to_numpy(dtype=float)
    pop = np.where(np.isnan(pop) | (pop < 0), 0.0, pop)
    return pop


def assign_cells_to_districts(cells: pd.DataFrame, boundaries: Path | None = None) -> pd.DataFrame:
    cols = [c for c in ["cell_id", "population"] if c in cells.columns]
    pts = gpd.GeoDataFrame(
        cells[cols].copy(), geometry=gpd.points_from_xy(cells["lon"], cells["lat"]), crs="EPSG:4326"
    )
    gdf = gpd.read_file(boundaries or BOUNDARIES)[["shapeName", "shapeID", "geometry"]]
    return gpd.sjoin(pts, gdf, how="left", predicate="within")


def build_weights(db: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (cell_district_weight, district_population) DataFrames."""
    cells = load_power_cells(db)
    pop = raster_cell_population(cells)
    cells["population"] = pop

    assigned = assign_cells_to_districts(cells)
    assigned = assigned[["cell_id", "population", "shapeName", "shapeID"]]
    assigned["coverage"] = np.where(assigned["population"] > 0, "covered", "no_raster")

    # District totals (cells with no district -> 'unassigned').
    district = (
        assigned.assign(district=assigned["shapeName"].fillna("UNASSIGNED"))
        .groupby("district", as_index=False)
        .agg(population=("population", "sum"), n_cells=("cell_id", "count"))
    )
    return assigned, district


def store_weights(assigned: pd.DataFrame, district: pd.DataFrame, db: Path | None = None) -> None:
    """Deprecated centroid-based writer (superseded by store_district_weights).

    Writes to legacy_* tables so the centroid method cannot silently overwrite the
    area-weighted geo.cell_district_weight / geo.district_population.
    """
    con = duckdb.connect(str(db or POWER_DB))
    try:
        con.execute("create schema if not exists geo")
        con.register("_cell", assigned)
        con.execute(
            "create or replace table geo.legacy_cell_district_weight as select * from _cell"
        )
        con.unregister("_cell")
        con.register("_dist", district)
        con.execute("create or replace table geo.legacy_district_population as select * from _dist")
        con.unregister("_dist")
    finally:
        con.close()


def build_state_weights(db: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Area-weighted cell->state weights (the correct method).

    Each POWER cell box is intersected with the state polygons (geoBoundaries ADM2
    dissolved by LGD state), and the WorldPop population in each (cell x state)
    overlap is computed with exact_extract. A cell may contribute to several states.
    Returns (cell_state_weight, state_population).

    This replaces the earlier centroid point-in-polygon assignment, which was shown
    to have a median ~31% district-level and ~15% state-level relative error and to
    miss sub-grid states entirely.
    """
    cells = load_power_cells(db)
    boxes = cell_boxes(cells)

    gdf = gpd.read_file(BOUNDARIES)[["shapeName", "geometry"]]
    gdf["state"] = gdf["shapeName"].map(district_to_state_map())
    states = gdf[gdf["state"].notna()].dissolve("state").reset_index()[["state", "geometry"]]

    pieces = gpd.overlay(boxes, states, how="intersection", keep_geom_type=True)
    pieces = pieces[~pieces.geometry.is_empty].reset_index(drop=True)
    pop = exact_extract(str(RASTER), pieces, ["sum"], output="pandas")["sum"].to_numpy(dtype=float)
    pieces["population"] = np.where(np.isnan(pop) | (pop < 0), 0.0, pop)

    weights = (
        pieces[["cell_id", "state", "population"]]
        .groupby(["cell_id", "state"], as_index=False)["population"]
        .sum()
    )
    weights = weights[weights["population"] > 0].reset_index(drop=True)

    state_pop = weights.groupby("state", as_index=False).agg(
        population=("population", "sum"), n_cells=("cell_id", "count")
    )
    return weights, state_pop


def store_state_weights(
    weights: pd.DataFrame, state_pop: pd.DataFrame, db: Path | None = None
) -> None:
    con = duckdb.connect(str(db or POWER_DB))
    try:
        con.execute("create schema if not exists geo")
        con.register("_w", weights)
        con.execute("create or replace table geo.cell_state_weight as select * from _w")
        con.unregister("_w")
        con.register("_s", state_pop)
        con.execute("create or replace table geo.state_population as select * from _s")
        con.unregister("_s")
    finally:
        con.close()


def build_district_weights(db: Path | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Area-weighted cell->district weights (the correct method, replacing centroid).

    Each POWER cell box is intersected with the geoBoundaries ADM2 polygons, and the
    WorldPop population in each (cell x district) overlap is exact-extracted. A cell may
    contribute to several districts. Returns (cell_district_weight, district_population).
    """
    cells = load_power_cells(db)
    boxes = cell_boxes(cells)

    gdf = gpd.read_file(BOUNDARIES)[["shapeName", "shapeID", "geometry"]]
    pieces = gpd.overlay(boxes, gdf, how="intersection", keep_geom_type=True)
    pieces = pieces[~pieces.geometry.is_empty].reset_index(drop=True)
    pop = exact_extract(str(RASTER), pieces, ["sum"], output="pandas")["sum"].to_numpy(dtype=float)
    pieces["population"] = np.where(np.isnan(pop) | (pop < 0), 0.0, pop)

    weights = (
        pieces[["cell_id", "shapeName", "shapeID", "population"]]
        .groupby(["cell_id", "shapeName", "shapeID"], as_index=False)["population"]
        .sum()
    )
    weights = weights[weights["population"] > 0].reset_index(drop=True)

    district_pop = weights.groupby(["shapeName", "shapeID"], as_index=False).agg(
        population=("population", "sum"), n_cells=("cell_id", "count")
    )
    return weights, district_pop


def store_district_weights(
    weights: pd.DataFrame, district_pop: pd.DataFrame, db: Path | None = None
) -> None:
    con = duckdb.connect(str(db or POWER_DB))
    try:
        con.execute("create schema if not exists geo")
        con.register("_w", weights)
        con.execute("create or replace table geo.cell_district_weight as select * from _w")
        con.unregister("_w")
        con.register("_d", district_pop)
        con.execute("create or replace table geo.district_population as select * from _d")
        con.unregister("_d")
    finally:
        con.close()
