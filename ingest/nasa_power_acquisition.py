"""Acquire the specifically missing NASA POWER Jan–Mar 2026 increment."""

from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import tempfile
import time
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
POWER_ROOT = ROOT / "data" / "raw" / "nasa_power"
ENDPOINT = "https://power.larc.nasa.gov/api/temporal/daily/regional"
START_DATE = date(2026, 1, 1)
END_DATE = date(2026, 3, 31)
FILL_VALUE = -999.0


def _sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _dates() -> list[str]:
    result = []
    current = START_DATE
    while current <= END_DATE:
        result.append(current.strftime("%Y%m%d"))
        current += timedelta(days=1)
    return result


def _atomic_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.", delete=False
    ) as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
        temp_path = Path(stream.name)
    os.replace(temp_path, path)


def _validate_payload(
    payload: dict,
    *,
    parameter: str,
    expected_dates: set[str],
    baseline_path: Path,
    tile: dict,
) -> tuple[dict, int]:
    if payload.get("type") != "FeatureCollection":
        raise ValueError(f"NASA POWER response is not a FeatureCollection for {parameter}")
    features = payload.get("features")
    if not isinstance(features, list) or not features:
        raise ValueError(f"NASA POWER response has no features for {parameter}")
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    baseline_coordinates = {
        (float(feature["geometry"]["coordinates"][0]), float(feature["geometry"]["coordinates"][1]))
        for feature in baseline["features"]
    }
    coordinates: set[tuple[float, float]] = set()
    value_count = 0
    missing_count = 0
    for feature in features:
        try:
            values = feature["properties"]["parameter"][parameter]
            geometry = feature["geometry"]
            longitude = float(geometry["coordinates"][0])
            latitude = float(geometry["coordinates"][1])
        except (KeyError, TypeError, ValueError, IndexError) as exc:
            raise ValueError(f"Malformed NASA POWER {parameter} feature") from exc
        if not isinstance(values, dict) or set(values) != expected_dates:
            raise ValueError(f"Incomplete or unexpected {parameter} dates in API response")
        coordinate = (longitude, latitude)
        if coordinate in coordinates:
            raise ValueError(f"Duplicate coordinate in {parameter} response: {coordinate}")
        if coordinate not in baseline_coordinates:
            raise ValueError(f"2026 coordinate grid differs from 2025 for {parameter}")
        if not (
            tile["longitude_min"] <= longitude <= tile["longitude_max"]
            and tile["latitude_min"] <= latitude <= tile["latitude_max"]
        ):
            raise ValueError(f"Coordinate falls outside configured tile: {coordinate}")
        coordinates.add(coordinate)
        for raw_value in values.values():
            value = float(raw_value)
            if not math.isfinite(value):
                raise ValueError(f"Non-finite {parameter} value in source response")
            missing_count += value == FILL_VALUE
            value_count += 1
    if coordinates != baseline_coordinates:
        raise ValueError(f"2026 coordinate grid coverage differs from 2025 for {parameter}")
    if len(payload.get("parameters", {}).get(parameter, {}).get("units", "")) == 0:
        raise ValueError(f"NASA POWER response lacks unit metadata for {parameter}")
    metadata = payload.get("header", {})
    if metadata.get("time_standard") != "LST":
        raise ValueError(f"NASA POWER response is not in LST for {parameter}")
    return {
        "grid_cells": len(features),
        "value_count": value_count,
        "missing_values": missing_count,
        "coordinate_min_lon": min(lon for lon, _ in coordinates),
        "coordinate_max_lon": max(lon for lon, _ in coordinates),
        "coordinate_min_lat": min(lat for _, lat in coordinates),
        "coordinate_max_lat": max(lat for _, lat in coordinates),
        "units": payload["parameters"][parameter]["units"],
        "official_name": payload["parameters"][parameter].get("longname"),
    }, value_count


def _request_url(parameter: str, tile: dict) -> str:
    query = urlencode(
        {
            "parameters": parameter,
            "community": "AG",
            "longitude-min": tile["longitude_min"],
            "longitude-max": tile["longitude_max"],
            "latitude-min": tile["latitude_min"],
            "latitude-max": tile["latitude_max"],
            "start": START_DATE.strftime("%Y%m%d"),
            "end": END_DATE.strftime("%Y%m%d"),
            "format": "JSON",
            "time-standard": "LST",
        }
    )
    return f"{ENDPOINT}?{query}"


def _fetch(url: str, output: Path) -> tuple[int, int]:
    last_error: Exception | None = None
    for attempt in range(1, 4):
        try:
            result = subprocess.run(
                [
                    "curl",
                    "--fail",
                    "--silent",
                    "--show-error",
                    "--location",
                    "--connect-timeout",
                    "20",
                    "--max-time",
                    "180",
                    "--output",
                    str(output),
                    "--write-out",
                    "%{http_code}",
                    url,
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            status_text = result.stdout.strip()
            if result.returncode == 0 and status_text == "200":
                return int(status_text), attempt
            last_error = RuntimeError(
                f"curl exit={result.returncode}, HTTP={status_text}, stderr={result.stderr[-500:]}"
            )
        except OSError as exc:
            last_error = exc
        if attempt < 3:
            time.sleep(2 * attempt)
    raise RuntimeError(f"NASA POWER request failed after 3 attempts: {last_error}")


def acquire_nasa_power_q1_2026(source_dir: str | Path = POWER_ROOT) -> dict:
    root = Path(source_dir).expanduser().resolve()
    summary_path = root / "acquisition_summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    parameters = summary["parameters"]
    tiles = summary["tiles"]
    if summary.get("community") != "AG" or summary.get("time_standard") != "LST":
        raise ValueError("NASA POWER acquisition configuration differs from project contract")
    if not set(parameters) == {"T2M_MAX", "T2M_MIN", "RH2M", "T2MWET", "T2MDEW"}:
        raise ValueError("NASA POWER parameter configuration differs from project contract")
    expected_dates = set(_dates())
    prior_manifest_path = root / "response_validation_manifest.json"
    prior_manifest = json.loads(prior_manifest_path.read_text(encoding="utf-8"))
    prior_files = {entry["path"]: entry for entry in prior_manifest["files"]}
    prior_log_path = root / "acquisition_log.jsonl"
    existing_log_lines = prior_log_path.read_text(encoding="utf-8").splitlines()
    logged_paths = {json.loads(line).get("path") for line in existing_log_lines if line.strip()}
    increment_files: list[dict] = []
    new_missing_values = 0
    new_retry_attempts = 0
    requests_completed = 0

    for parameter in parameters:
        for tile in tiles:
            tile_name = (
                f"tile_{tile['tile_id']:02d}_lat_{tile['latitude_min']}_{tile['latitude_max']}"
                f"_lon_{tile['longitude_min']}_{tile['longitude_max']}"
            )
            relative = f"{parameter}/{tile_name}/2026.json"
            target = root / relative
            baseline_path = root / parameter / tile_name / "2025.json"
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                body = target.read_bytes()
                http_status, attempts = 200, 0
                retrieved = datetime.fromtimestamp(target.stat().st_mtime, UTC).isoformat()
                prior_entry = prior_files.get(relative)
                if prior_entry and (
                    len(body) != prior_entry["bytes"]
                    or hashlib.sha256(body).hexdigest() != prior_entry["sha256"]
                ):
                    raise ValueError(f"Existing NASA POWER response hash mismatch: {relative}")
            else:
                url = _request_url(parameter, tile)
                with tempfile.NamedTemporaryFile(
                    dir=target.parent, prefix=".nasa_power_2026_", delete=False
                ) as temp_stream:
                    temp_path = Path(temp_stream.name)
                try:
                    http_status, attempts = _fetch(url, temp_path)
                    body = temp_path.read_bytes()
                    payload = json.loads(body)
                    metadata, _ = _validate_payload(
                        payload,
                        parameter=parameter,
                        expected_dates=expected_dates,
                        baseline_path=baseline_path,
                        tile=tile,
                    )
                    os.replace(temp_path, target)
                    retrieved = datetime.now(UTC).isoformat()
                except Exception:
                    temp_path.unlink(missing_ok=True)
                    raise
            payload = json.loads(body)
            metadata, value_count = _validate_payload(
                payload,
                parameter=parameter,
                expected_dates=expected_dates,
                baseline_path=baseline_path,
                tile=tile,
            )
            digest = hashlib.sha256(body).hexdigest()
            byte_count = len(body)
            new_missing_values += metadata["missing_values"]
            new_retry_attempts += max(0, attempts - 1)
            requests_completed += 1
            item = {
                "path": relative,
                "bytes": byte_count,
                "sha256": digest,
                "parameter": parameter,
                "tile_directory": tile_name,
                "year": 2026,
                "source_observations": value_count,
                "source_features": metadata["grid_cells"],
                "status": "verified_existing" if attempts == 0 else "acquired_and_verified",
                "http_status": http_status,
                "attempts": attempts,
                "retrieved_at_utc": retrieved,
                **metadata,
            }
            increment_files.append(item)
            if relative not in logged_paths:
                log_entry = {
                    "status": "success",
                    "path": relative,
                    "url": _request_url(parameter, tile),
                    "retrieved_at_utc": retrieved,
                    "response_bytes": byte_count,
                    "attempts": attempts,
                    "http_status": http_status,
                    "parameter": parameter,
                    "official_name": metadata["official_name"],
                    "units": metadata["units"],
                    "grid_cells": metadata["grid_cells"],
                    "dates": len(expected_dates),
                    "expected_values": value_count,
                    "missing_values": metadata["missing_values"],
                    "fill_value": FILL_VALUE,
                    "coordinate_min_lon": metadata["coordinate_min_lon"],
                    "coordinate_max_lon": metadata["coordinate_max_lon"],
                    "coordinate_min_lat": metadata["coordinate_min_lat"],
                    "coordinate_max_lat": metadata["coordinate_max_lat"],
                    "time_standard": "LST",
                    "community": "AG (requested; API response header does not echo community)",
                }
                logged_paths.add(relative)
                with prior_log_path.open("a", encoding="utf-8") as log_stream:
                    log_stream.write(json.dumps(log_entry, separators=(",", ":")) + "\n")
            print(f"verified {requests_completed}/55 {relative}", flush=True)

    current_paths = {path.relative_to(root).as_posix() for path in root.glob("*/tile_*/*.json")}
    expected_paths = set(prior_files) | {entry["path"] for entry in increment_files}
    if current_paths != expected_paths or len(increment_files) != 55:
        raise ValueError(
            f"NASA POWER response inventory mismatch after Q1 increment: "
            f"missing={len(expected_paths - current_paths)}, "
            f"unexpected={len(current_paths - expected_paths)}"
        )

    # Ensure the increment is complete at every cell-date and parameter/tile combination.
    cell_grids = {
        (entry["parameter"], entry["tile_directory"]): entry["source_features"]
        for entry in increment_files
    }
    if len(cell_grids) != 55 or any(
        entry["source_observations"] != entry["source_features"] * 90 for entry in increment_files
    ):
        raise ValueError("NASA POWER Q1 cell-date coverage is incomplete")

    combined_files = prior_manifest["files"] + [
        {
            key: entry[key]
            for key in (
                "path",
                "bytes",
                "sha256",
                "parameter",
                "tile_directory",
                "year",
                "source_observations",
                "source_features",
            )
        }
        for entry in increment_files
        if entry["path"] not in prior_files
    ]
    total_bytes = sum(entry["bytes"] for entry in combined_files)
    total_files = len(combined_files)
    updated_manifest = dict(prior_manifest)
    updated_manifest["validated_on"] = date.today().isoformat()
    updated_manifest["validation_scope"] = (
        "All acquired original NASA POWER response JSON files for 2010-2025 and 2026 Q1; "
        "source files are preserved."
    )
    acquisition = dict(prior_manifest["acquisition"])
    acquisition.update(
        date_range=["2010-01-01", END_DATE.isoformat()],
        expected_responses=total_files,
        verified_responses=total_files,
        bytes=total_bytes,
    )
    updated_manifest["acquisition"] = acquisition
    checks = dict(prior_manifest["checks"])
    previous_q1_responses = int(checks.get("q1_2026_responses", 0))
    previous_q1_missing = int(checks.get("q1_2026_missing_values", 0))
    checks.update(
        all_expected_response_paths_present=True,
        response_log_bytes_match_files=True,
        api_json_valid_and_expected_feature_collection=True,
        parameter_tile_period_and_lst_match_request=True,
        daily_dates_complete_per_feature=True,
        coordinates_inside_requested_tiles_and_grids_stable=True,
        numeric_values_finite=True,
        source_sha256_recorded=True,
        q1_2026_responses=55,
        q1_2026_observation_dates=90,
        q1_2026_missing_values=new_missing_values,
        preserved_minus_999_values=(
            int(checks.get("preserved_minus_999_values", 0))
            - previous_q1_missing
            + new_missing_values
        ),
    )
    updated_manifest["checks"] = checks
    updated_manifest["files"] = combined_files
    _atomic_json(prior_manifest_path, updated_manifest)

    updated_summary = dict(summary)
    updated_summary.update(
        expected_requests=total_files,
        verified_successful_files=total_files,
        failed_requests=0,
        download_bytes=total_bytes,
        retry_attempts=int(summary.get("retry_attempts", 0))
        + (new_retry_attempts if previous_q1_responses == 0 else 0),
        missing_values_counted=(
            int(summary.get("missing_values_counted", 0)) - previous_q1_missing + new_missing_values
        ),
        date_range=["2010-01-01", END_DATE.isoformat()],
        request_count_expected=total_files,
        incremental_request_count=55,
        incremental_date_range=[START_DATE.isoformat(), END_DATE.isoformat()],
        generated_at_utc=datetime.now(UTC).isoformat(),
    )
    _atomic_json(summary_path, updated_summary)
    increment_manifest = {
        "increment": "2026-01-01/2026-03-31",
        "endpoint": ENDPOINT,
        "community": "AG",
        "time_standard": "LST",
        "parameters": parameters,
        "tiles": tiles,
        "expected_requests": 55,
        "verified_requests": requests_completed,
        "expected_dates_per_feature": 90,
        "files": increment_files,
        "source_values_preserved": True,
    }
    _atomic_json(root / "acquisition_2026_q1_manifest.json", increment_manifest)
    return increment_manifest
