"""Prepare NWIC Survey of India-attributed state boundaries as web GeoJSON.

The source is supplied as a ZIP containing a shapefile in EPSG:7755
(WGS 84 / India NSF LCC). MapLibre expects GeoJSON coordinates in WGS 84
(longitude/latitude, EPSG:4326). The script preserves all state/UT features,
canonicalizes display names, and can explicitly repair invalid geometry or
apply topology-preserving simplification for cartographic display.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import geopandas as gpd
import shapely

EXPECTED_FEATURE_COUNT = 36
EXPECTED_SOURCE_EPSG = 7755
TARGET_CRS = "EPSG:4326"
STATE_NAMES = {
    "Andaman & Nicobar Island": "Andaman And Nicobar Islands",
    "Arunanchal Pradesh": "Arunachal Pradesh",
    "Dadra & Nagar Havelli and Daman & Diu": "The Dadra And Nagar Haveli And Daman And Diu",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        required=True,
        type=Path,
        help="NWIC state_NWIC_shp.zip archive",
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Destination GeoJSON path (EPSG:4326)",
    )
    parser.add_argument(
        "--make-valid",
        action="store_true",
        help="Repair invalid source geometries with Shapely make_valid before conversion.",
    )
    parser.add_argument(
        "--simplify-meters",
        type=float,
        default=0,
        help="Optional topology-preserving cartographic simplification in source CRS meters.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    source = args.input.expanduser().resolve()
    destination = args.output.expanduser().resolve()

    if not source.is_file():
        print(f"Input archive does not exist: {source}", file=sys.stderr)
        return 2

    try:
        boundaries = gpd.read_file(source)
    except Exception as exc:
        print(f"Could not read shapefile archive {source}: {exc}", file=sys.stderr)
        return 2

    if boundaries.crs is None or boundaries.crs.to_epsg() != EXPECTED_SOURCE_EPSG:
        actual = boundaries.crs.to_string() if boundaries.crs else "missing CRS"
        print(
            f"Expected source EPSG:{EXPECTED_SOURCE_EPSG}; found {actual}. No output written.",
            file=sys.stderr,
        )
        return 2

    if len(boundaries) != EXPECTED_FEATURE_COUNT:
        print(
            f"Expected {EXPECTED_FEATURE_COUNT} state/UT features; found {len(boundaries)}. "
            "No output written.",
            file=sys.stderr,
        )
        return 2

    required_fields = {"state_name", "state", "src_agency"}
    missing_fields = required_fields.difference(boundaries.columns)
    if missing_fields:
        print(
            f"Source is missing expected fields: {', '.join(sorted(missing_fields))}. "
            "No output written.",
            file=sys.stderr,
        )
        return 2

    if boundaries["state_name"].isna().any() or boundaries["state_name"].nunique() != len(
        boundaries
    ):
        print("State/UT names are missing or duplicated. No output written.", file=sys.stderr)
        return 2

    agencies = boundaries["src_agency"].dropna().astype(str).unique()
    if len(agencies) != 1 or "Survey of India" not in agencies[0]:
        print(
            f"Unexpected source agency values: {agencies.tolist()}. No output written.",
            file=sys.stderr,
        )
        return 2

    if boundaries.geometry.isna().any() or boundaries.geometry.is_empty.any():
        print("Source contains missing or empty geometries. No output written.", file=sys.stderr)
        return 2

    invalid_count = int((~boundaries.geometry.is_valid).sum())
    if invalid_count and not args.make_valid:
        print(
            f"Source contains {invalid_count} invalid geometries. "
            "No output written; rerun with --make-valid only after reviewing the source.",
            file=sys.stderr,
        )
        return 2
    if invalid_count:
        boundaries.geometry = boundaries.geometry.map(
            lambda geometry: shapely.make_valid(geometry) if not geometry.is_valid else geometry
        )
        if (~boundaries.geometry.is_valid).any():
            print(
                "Geometry repair did not resolve all invalid features. No output written.",
                file=sys.stderr,
            )
            return 2

    if args.simplify_meters < 0:
        print("--simplify-meters must be zero or greater. No output written.", file=sys.stderr)
        return 2
    if args.simplify_meters:
        boundaries.geometry = boundaries.geometry.simplify(
            args.simplify_meters, preserve_topology=True
        )

    source_names = boundaries["state_name"].astype(str)
    boundaries["source_state_name"] = source_names
    boundaries["state_code"] = boundaries["state"].astype(str)
    boundaries["state"] = source_names.map(STATE_NAMES).fillna(source_names)
    if boundaries["state"].nunique() != len(boundaries):
        print(
            "Canonical state/UT display names are duplicated. No output written.", file=sys.stderr
        )
        return 2

    converted = boundaries.to_crs(TARGET_CRS)
    min_x, min_y, max_x, max_y = converted.total_bounds
    if not (60 <= min_x < max_x <= 101 and 0 <= min_y < max_y <= 41):
        print(
            f"Converted bounds look outside India: {converted.total_bounds}. No output written.",
            file=sys.stderr,
        )
        return 2

    destination.parent.mkdir(parents=True, exist_ok=True)
    output = converted.to_json(drop_id=True, to_wgs84=True)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.write_text(output, encoding="utf-8")
    temporary.replace(destination)

    print(f"Wrote {destination}")
    print(
        f"Features: {len(converted)}; source CRS: EPSG:{EXPECTED_SOURCE_EPSG}; "
        f"target CRS: {TARGET_CRS}"
    )
    print(f"Bounds [west, south, east, north]: {min_x:.6f}, {min_y:.6f}, {max_x:.6f}, {max_y:.6f}")
    print(f"Source agency: {agencies[0]}; invalid geometries repaired: {invalid_count}")
    print(f"Topology-preserving simplification: {args.simplify_meters:g} source CRS meters")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
