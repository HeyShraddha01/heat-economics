"""Extract published, age-6+ state tables from the official TUS 2024 report."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pandas as pd
import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
TUS_ROOT = ROOT / "data" / "raw" / "time_use_survey"
REPORT_NAME = "TUS_Report_2024_28.03.2025F.pdf"
OUTPUT = ROOT / "dbt" / "seeds" / "tus_2024_published.csv"
GENDER_AREAS = (
    "rural_male",
    "rural_female",
    "rural_person",
    "urban_male",
    "urban_female",
    "urban_person",
    "rural_urban_male",
    "rural_urban_female",
    "rural_urban_person",
)


def _sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _number(raw: str | None) -> float | None:
    token = (raw or "").strip().replace(",", "")
    if not token or token in {"-", "—", "#"}:
        return None
    try:
        return float(token)
    except ValueError:
        return None


def extract_tus_published(report_path: str | Path | None = None) -> tuple[pd.DataFrame, dict]:
    """Return state/UT and All India published tables 6.1 and 7.1 with page provenance."""
    path = Path(report_path) if report_path else TUS_ROOT / REPORT_NAME
    path = path.resolve()
    metadata = json.loads((TUS_ROOT / "source_metadata.json").read_text(encoding="utf-8"))
    entries = {entry["filename"]: entry for entry in metadata["files"]}
    expected = entries.get(path.name)
    if expected is None:
        raise ValueError("The selected TUS PDF is not in the acquired source manifest")
    digest = _sha256(path)
    if digest != expected["sha256"] or path.stat().st_size != expected["bytes"]:
        raise ValueError("TUS report integrity does not match its source manifest")

    rows_out: list[dict] = []
    warnings: list[str] = []
    page_status: list[dict] = []
    with pdfplumber.open(path) as pdf:
        for page_number, page in enumerate(pdf.pages, 1):
            text = page.extract_text() or ""
            match = re.search(r"statement\s*(6\.1|7\.1)", text, re.IGNORECASE)
            if not match:
                continue
            table_id = f"Statement {match.group(1)}"
            basis = "per_participant" if match.group(1) == "6.1" else "per_person"
            table = next(
                (
                    candidate
                    for candidate in (page.extract_tables() or [])
                    if candidate
                    and len(candidate[0]) == 10
                    and any(
                        "major divisions" in str(cell or "").casefold()
                        for row in candidate[:2]
                        for cell in row
                    )
                    and len(candidate) > 3
                    and any("(1)" in str(cell or "") for row in candidate[:4] for cell in row)
                ),
                None,
            )
            if table is None:
                if not any(
                    "major divisions of TUS activity classification" in line.casefold()
                    for line in text.splitlines()
                ):
                    continue
                warnings.append(
                    f"{table_id} page {page_number}: expected 10-column table not found"
                )
                continue
            header_json = json.dumps(table[:4], ensure_ascii=False)
            state_label: str | None = None
            page_rows = 0
            for row_number, table_row in enumerate(table[4:], 5):
                if len(table_row) != 10:
                    warnings.append(f"{table_id} page {page_number}: row width {len(table_row)}")
                    continue
                label = str(table_row[0] or "").strip()
                values = [
                    str(value).strip() if value is not None else "" for value in table_row[1:]
                ]
                if not label and not any(values):
                    continue
                if label and not any(values):
                    state_label = label
                    continue
                if not label:
                    warnings.append(f"{table_id} page {page_number}: activity row lacks label")
                    continue
                numeric_values = [_number(value) for value in values]
                if not any(value is not None for value in numeric_values):
                    continue
                record = {
                    "reference_year": 2024,
                    "age_base": "6 years and above",
                    "measure_basis": basis,
                    "state_source_label": state_label,
                    "activity_source_label": label,
                    "unit": "minutes per day",
                    "source_file": path.name,
                    "source_sha256": digest,
                    "source_page": page_number,
                    "source_table": table_id,
                    "source_table_row": row_number,
                    "source_header_json": header_json,
                    "source_values_json": json.dumps(values, ensure_ascii=False),
                    "extraction_method": "pdfplumber embedded-text table extraction; no OCR",
                }
                record.update(dict(zip(GENDER_AREAS, numeric_values, strict=True)))
                rows_out.append(record)
                page_rows += 1
            page_status.append(
                {"page": page_number, "table": table_id, "rows": page_rows, "state": state_label}
            )

    if warnings:
        raise ValueError("TUS published-table extraction warnings: " + "; ".join(warnings[:10]))
    frame = pd.DataFrame(rows_out)
    if frame.empty:
        raise ValueError("No TUS published tables 6.1/7.1 were extracted")
    manifest = {
        "source_file": path.name,
        "source_sha256": digest,
        "source_bytes": path.stat().st_size,
        "page_count": len(pdf.pages),
        "extracted_rows": len(frame),
        "table_rows": frame.groupby("source_table").size().to_dict(),
        "unique_source_states": int(frame["state_source_label"].nunique()),
        "source_page_count_by_table": pd.DataFrame(page_status).groupby("table").size().to_dict(),
        "validation": {
            "source_integrity_matches_metadata": True,
            "source_tables_have_page_and_row_provenance": True,
            "all_rows_use_age_6_plus_base": bool(frame["age_base"].eq("6 years and above").all()),
            "both_measure_definitions_retained_separately": set(frame["measure_basis"])
            == {"per_participant", "per_person"},
        },
        "pages": page_status,
    }
    return frame, manifest


def write_tus_seed(output_path: str | Path = OUTPUT) -> int:
    frame, manifest = extract_tus_published()
    (TUS_ROOT / "extraction_validation_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    target = Path(output_path)
    if target.exists():
        existing = pd.read_csv(
            target, dtype={"state_source_label": "string", "activity_source_label": "string"}
        )
        try:
            pd.testing.assert_frame_equal(existing, frame, check_dtype=False)
        except AssertionError:
            raise FileExistsError(
                "Existing TUS seed differs from reproducible extraction"
            ) from None
        return len(existing)
    target.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(target, index=False)
    return len(frame)
