"""Chunked reader for the official PLFS 2025 person-level CSV.

This path keeps the official field names and is intentionally separate from
``ingest.plfs`` and the synthetic/fixed-width layout.
"""

from __future__ import annotations

import csv
from collections.abc import Iterator, Mapping
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
LAYOUT_PATH = REPO_ROOT / "fixtures" / "layouts" / "plfs_2025_layout.yaml"
CONTRACT_PATH = REPO_ROOT / "docs" / "contracts" / "plfs_2025_person_csv.yaml"


class PLFSCsvValidationError(ValueError):
    """A schema or value validation error with no source-row contents."""


def load_plfs_csv_layout(path: str | Path = LAYOUT_PATH) -> dict:
    with Path(path).open(encoding="utf-8") as stream:
        layout = yaml.safe_load(stream)
    if not isinstance(layout, dict) or not isinstance(layout.get("fields"), list):
        raise PLFSCsvValidationError("Invalid PLFS CSV layout structure")
    return layout


def load_plfs_csv_contract(path: str | Path = CONTRACT_PATH) -> dict:
    with Path(path).open(encoding="utf-8") as stream:
        contract = yaml.safe_load(stream)
    if not isinstance(contract, dict) or not isinstance(contract.get("columns"), dict):
        raise PLFSCsvValidationError("Invalid PLFS CSV contract structure")
    return contract


def _check_contract_layout(contract: Mapping, layout: Mapping) -> list[str]:
    fields = layout.get("fields", [])
    headers = [field.get("csv_header") for field in fields]
    if not headers or any(not isinstance(header, str) for header in headers):
        raise PLFSCsvValidationError("Layout has missing or invalid CSV header names")
    if len(headers) != len(set(headers)):
        raise PLFSCsvValidationError("Layout contains duplicate CSV header names")

    columns = contract["columns"]
    allowed = columns.get("allowed_values", {})
    required = columns.get("required", [])
    nullable = columns.get("nullable_activity", [])
    non_nullable = columns.get("non_nullable", [])
    semantic = columns.get("semantic_fields", {})
    for name, spec in semantic.items():
        if "allowed_values" in spec and allowed.get(name) != spec["allowed_values"]:
            raise PLFSCsvValidationError(
                f"Allowed values for {name} do not match its semantic contract"
            )
    unknown = (set(required) | set(nullable) | set(non_nullable) | set(semantic)) - set(headers)
    if unknown:
        raise PLFSCsvValidationError(
            f"Contract fields are absent from the layout: {sorted(unknown)}"
        )
    overlap = set(nullable) & set(non_nullable)
    if overlap:
        raise PLFSCsvValidationError(
            f"Contract marks fields both nullable and non-nullable: {sorted(overlap)}"
        )
    if not set(non_nullable).issubset(required):
        raise PLFSCsvValidationError("Every non-nullable field must also be a required column")
    if columns.get("default_storage_type") != "string":
        raise PLFSCsvValidationError("Unsupported default storage type in PLFS CSV contract")
    for name, spec in semantic.items():
        if spec.get("storage_type") not in {"string", "numeric_string"}:
            raise PLFSCsvValidationError(f"Unsupported storage type in contract for {name}")
    if columns.get("semantic_fields", {}).get("mult", {}).get("storage_type") != "numeric_string":
        raise PLFSCsvValidationError("MULT must be declared as numeric text in the contract")
    for name, spec in semantic.items():
        if spec.get("nullable", True) is False and name not in non_nullable:
            raise PLFSCsvValidationError(
                f"Non-nullable semantic field {name} must be listed as non-nullable"
            )
        if name in nullable and spec.get("nullable") is not True:
            raise PLFSCsvValidationError(
                f"Nullable activity field {name} must be declared nullable"
            )
    return headers


def validate_person_csv_chunk(
    frame: pd.DataFrame,
    contract: Mapping | None = None,
    layout: Mapping | None = None,
) -> None:
    """Validate one chunk against the checked-in executable contract and layout."""
    contract = contract or load_plfs_csv_contract()
    layout = layout or load_plfs_csv_layout()
    expected_headers = _check_contract_layout(contract, layout)
    actual_headers = list(frame.columns)
    required = contract["columns"].get("required", [])
    missing = sorted(set(required) - set(actual_headers))
    if missing:
        raise PLFSCsvValidationError(f"CSV chunk is missing required columns: {missing}")
    if actual_headers != expected_headers:
        raise PLFSCsvValidationError("CSV chunk columns do not match the official layout order")

    columns = contract["columns"]
    allowed = columns.get("allowed_values", {})
    for name in actual_headers:
        series = frame[name]
        present = series.dropna()
        if not present.map(lambda value: isinstance(value, str)).all():
            raise PLFSCsvValidationError(f"Column {name} contains non-string source values")

    for name in columns.get("non_nullable", []):
        blank = frame[name].isna() | frame[name].astype("string").str.strip().eq("")
        count = int(blank.sum())
        if count:
            raise PLFSCsvValidationError(f"Non-nullable field {name} has {count} blank values")

    for name in columns.get("nullable_activity", []):
        if name not in columns.get("semantic_fields", {}):
            raise PLFSCsvValidationError(
                f"Nullable activity field {name} has no executable semantic type declaration"
            )

    for name, values in allowed.items():
        invalid = ~frame[name].isin(values)
        count = int(invalid.sum())
        if count:
            raise PLFSCsvValidationError(f"Field {name} has {count} values outside its contract")

    for name in ("st", "dc"):
        width = int(columns["semantic_fields"][name]["width"])
        invalid = frame[name].astype("string").str.len().ne(width)
        count = int(invalid.sum())
        if count:
            raise PLFSCsvValidationError(
                f"Geography code {name} has {count} values with incorrect width"
            )

    mult = pd.to_numeric(frame["mult"], errors="coerce").to_numpy(dtype=float)
    invalid_mult = ~np.isfinite(mult)
    if invalid_mult.any():
        raise PLFSCsvValidationError(
            f"MULT has {int(invalid_mult.sum())} blank, nonnumeric, or non-finite values"
        )


def final_weight_from_mult(mult: pd.Series) -> pd.Series:
    """Compute official PLFS final weights as MULT / 100, preserving the input."""
    values = pd.to_numeric(mult, errors="coerce").to_numpy(dtype=float)
    invalid = ~np.isfinite(values)
    if invalid.any():
        raise PLFSCsvValidationError(
            f"MULT has {int(invalid.sum())} blank, nonnumeric, or non-finite values"
        )
    return pd.Series(values / 100.0, index=mult.index, name="weight", dtype="float64")


def prepare_person_csv_chunk(
    frame: pd.DataFrame,
    contract: Mapping | None = None,
    layout: Mapping | None = None,
) -> pd.DataFrame:
    """Return official-name source fields plus a derived numeric ``weight`` column."""
    validate_person_csv_chunk(frame, contract=contract, layout=layout)
    prepared = frame.copy()
    prepared["weight"] = final_weight_from_mult(prepared["mult"])
    return prepared


def _validate_csv_header(path: Path, expected_headers: list[str]) -> None:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            actual_headers = next(csv.reader(stream))
    except (OSError, UnicodeError, StopIteration, csv.Error):
        raise PLFSCsvValidationError("Unable to read PLFS person CSV header") from None
    if actual_headers != expected_headers:
        missing = sorted(set(expected_headers) - set(actual_headers))
        unexpected = sorted(set(actual_headers) - set(expected_headers))
        raise PLFSCsvValidationError(
            "CSV header does not match the official layout "
            f"(missing_columns={len(missing)}, unexpected_columns={len(unexpected)}, "
            f"order_matches={actual_headers == expected_headers})"
        )


def _require_approved_source_path(path: Path) -> None:
    resolved = path.resolve()
    try:
        resolved.relative_to(REPO_ROOT)
    except ValueError:
        return
    try:
        resolved.relative_to(REPO_ROOT / "data" / "raw" / "plfs")
    except ValueError:
        raise PLFSCsvValidationError(
            "PLFS microdata inside the repository must be under data/raw/plfs"
        ) from None


def iter_plfs_person_csv(
    path: str | Path,
    *,
    chunksize: int = 100_000,
    layout_path: str | Path = LAYOUT_PATH,
    contract_path: str | Path = CONTRACT_PATH,
) -> Iterator[pd.DataFrame]:
    """Yield validated person CSV chunks with source columns stored as strings.

    The CSV path is mandatory and must resolve outside the repository or under the
    prescribed gitignored ``data/raw/plfs`` directory. No records are printed or
    included in exceptions.
    """
    if chunksize <= 0:
        raise ValueError("chunksize must be a positive integer")
    csv_path = Path(path).expanduser()
    _require_approved_source_path(csv_path)
    if not csv_path.is_file():
        raise FileNotFoundError("PLFS person CSV was not found at the supplied external path")

    contract = load_plfs_csv_contract(contract_path)
    layout = load_plfs_csv_layout(layout_path)
    headers = _check_contract_layout(contract, layout)
    _validate_csv_header(csv_path, headers)
    try:
        chunks = pd.read_csv(
            csv_path,
            dtype="string",
            keep_default_na=False,
            encoding="utf-8-sig",
            chunksize=chunksize,
        )
        for chunk in chunks:
            validate_person_csv_chunk(chunk, contract=contract, layout=layout)
            yield chunk
    except pd.errors.ParserError:
        raise PLFSCsvValidationError(
            "Malformed PLFS person CSV structure; source rows omitted"
        ) from None
