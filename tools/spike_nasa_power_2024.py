"""Bounded NASA POWER S2 feasibility spike for one tile-year.

This is deliberately not the production climate ingest. It makes five requests for the
established representative tile, retains no raw responses, and prints only feasibility
metrics needed for ADR 0001.
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

POWER_URL = "https://power.larc.nasa.gov/api/temporal/daily/regional"
PARAMETERS = ("T2M_MAX", "T2M_MIN", "RH2M", "T2MWET", "T2MDEW")
YEAR = 2024
LATITUDE_MIN = 20
LATITUDE_MAX = 30
LONGITUDE_MIN = 75
LONGITUDE_MAX = 85
PLANNED_YEARS = 16  # 2010 through 2025, inclusive
PLANNED_TILES = 9
MISSING_VALUE = -999


@dataclass(frozen=True)
class PayloadMetrics:
    parameter: str
    grid_cells: int
    requested_observations: int
    returned_observations: int
    missing_observations: int
    missing_percentage: float
    dates: tuple[str, ...]
    grid_signature: tuple[tuple[float, float], ...]


@dataclass(frozen=True)
class RequestMetrics:
    parameter: str
    http_status: int
    response_bytes: int
    elapsed_seconds: float
    grid_cells: int
    requested_observations: int
    returned_observations: int
    missing_observations: int
    missing_percentage: float


def expected_dates(year: int) -> tuple[str, ...]:
    current = date(year, 1, 1)
    end = date(year, 12, 31)
    dates = []
    while current <= end:
        dates.append(current.strftime("%Y%m%d"))
        current += timedelta(days=1)
    return tuple(dates)


def request_url(parameter: str, year: int = YEAR) -> str:
    if parameter not in PARAMETERS:
        raise ValueError(f"Unexpected NASA POWER parameter: {parameter}")
    query = urlencode(
        {
            "parameters": parameter,
            "community": "RE",
            "longitude-min": LONGITUDE_MIN,
            "longitude-max": LONGITUDE_MAX,
            "latitude-min": LATITUDE_MIN,
            "latitude-max": LATITUDE_MAX,
            "start": f"{year}0101",
            "end": f"{year}1231",
            "format": "JSON",
        }
    )
    return f"{POWER_URL}?{query}"


def analyze_payload(payload: dict[str, Any], parameter: str, year: int = YEAR) -> PayloadMetrics:
    if payload.get("type") != "FeatureCollection":
        raise ValueError("NASA POWER response is not a FeatureCollection")
    features = payload.get("features")
    if not isinstance(features, list) or not features:
        raise ValueError("NASA POWER response has no features")

    required_dates = expected_dates(year)
    required_date_set = set(required_dates)
    returned = 0
    missing = 0
    grid = []

    for feature in features:
        try:
            values = feature["properties"]["parameter"][parameter]
            coordinates = feature["geometry"]["coordinates"]
        except (KeyError, TypeError) as exc:
            raise ValueError(f"Malformed NASA POWER feature for {parameter}") from exc
        if not isinstance(values, dict):
            raise ValueError(f"Parameter values for {parameter} are not date-keyed")
        if set(values) != required_date_set:
            absent = len(required_date_set - set(values))
            extra = len(set(values) - required_date_set)
            raise ValueError(
                f"Unstable date structure for {parameter}: {absent} absent, {extra} extra"
            )
        if not isinstance(coordinates, list) or len(coordinates) < 2:
            raise ValueError(f"Malformed coordinates for {parameter}")
        grid.append((float(coordinates[0]), float(coordinates[1])))
        returned += len(values)
        missing += sum(value == MISSING_VALUE for value in values.values())

    requested = len(features) * len(required_dates)
    return PayloadMetrics(
        parameter=parameter,
        grid_cells=len(features),
        requested_observations=requested,
        returned_observations=returned,
        missing_observations=missing,
        missing_percentage=100.0 * missing / returned if returned else 0.0,
        dates=required_dates,
        grid_signature=tuple(sorted(grid)),
    )


def fetch_parameter(
    parameter: str, timeout: float = 180.0
) -> tuple[RequestMetrics, PayloadMetrics]:
    request = Request(request_url(parameter), headers={"User-Agent": "heat-economics-s2/1.0"})
    started = time.perf_counter()
    with urlopen(request, timeout=timeout) as response:  # noqa: S310 - fixed HTTPS endpoint
        body = response.read()
        status = response.status
    elapsed = time.perf_counter() - started
    if status != 200:
        raise RuntimeError(f"NASA POWER returned HTTP {status} for {parameter}")
    try:
        payload = json.loads(body)
    except json.JSONDecodeError as exc:
        raise ValueError(f"NASA POWER returned malformed JSON for {parameter}") from exc
    payload_metrics = analyze_payload(payload, parameter)
    request_metrics = RequestMetrics(
        parameter=parameter,
        http_status=status,
        response_bytes=len(body),
        elapsed_seconds=elapsed,
        grid_cells=payload_metrics.grid_cells,
        requested_observations=payload_metrics.requested_observations,
        returned_observations=payload_metrics.returned_observations,
        missing_observations=payload_metrics.missing_observations,
        missing_percentage=payload_metrics.missing_percentage,
    )
    return request_metrics, payload_metrics


def projected_full_pull(total_seconds: float, total_bytes: int) -> dict[str, float | int | bool]:
    scale = PLANNED_YEARS * PLANNED_TILES
    projected_seconds = total_seconds * scale
    return {
        "scale_factor": scale,
        "projected_requests": len(PARAMETERS) * scale,
        "projected_seconds": projected_seconds,
        "projected_hours": projected_seconds / 3600,
        "projected_bytes": total_bytes * scale,
        "within_one_day": projected_seconds < 86400,
    }


def run(timeout: float = 180.0) -> dict[str, Any]:
    started = time.perf_counter()
    requests = []
    payloads = []
    for parameter in PARAMETERS:
        request_metrics, payload_metrics = fetch_parameter(parameter, timeout=timeout)
        requests.append(request_metrics)
        payloads.append(payload_metrics)

    first = payloads[0]
    stable = all(
        payload.dates == first.dates and payload.grid_signature == first.grid_signature
        for payload in payloads[1:]
    )
    if not stable:
        raise ValueError("NASA POWER grid/date response structure differs across parameters")

    total_seconds = time.perf_counter() - started
    total_bytes = sum(item.response_bytes for item in requests)
    return {
        "scope": {
            "year": YEAR,
            "latitude": [LATITUDE_MIN, LATITUDE_MAX],
            "longitude": [LONGITUDE_MIN, LONGITUDE_MAX],
            "parameters": list(PARAMETERS),
        },
        "requests": [asdict(item) for item in requests],
        "response_structure_stable": stable,
        "total_elapsed_seconds": total_seconds,
        "total_response_bytes": total_bytes,
        "projection_2010_2025_nine_tiles": projected_full_pull(total_seconds, total_bytes),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeout", type=float, default=180.0)
    args = parser.parse_args()
    print(json.dumps(run(timeout=args.timeout), indent=2))


if __name__ == "__main__":
    main()
