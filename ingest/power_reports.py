"""Source-faithful extraction of CEA monthly and Grid-India daily PSP reports."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path

import duckdb
import pandas as pd
import pdfplumber
import xlrd

ROOT = Path(__file__).resolve().parents[1]
CEA_ROOT = ROOT / "data" / "raw" / "cea"
GRID_ROOT = ROOT / "data" / "raw" / "grid_india"
CEA_TABLE = "cea_power_supply_monthly"
GRID_TABLE = "grid_india_psp_daily"
REGIONS = ("NR", "WR", "SR", "ER", "NER", "TOTAL")
CEA_ENERGY_METRICS = (
    "energy_requirement_mu_net",
    "energy_supplied_mu_net",
    "energy_not_supplied_mu_net",
    "energy_not_supplied_pct",
)
CEA_PEAK_METRICS = (
    "peak_demand_mw_net",
    "peak_met_mw_net",
    "demand_not_met_mw_net",
    "demand_not_met_pct",
)
GRID_REGIONAL_LABELS = {
    "peak shortage (mw)": "peak_shortage_mw",
    "energy met (mu)": "energy_met_mu",
    "energy shortage (mu)": "energy_shortage_mu",
    "maximum demand met during the day (mw) (from nldc scada)": "max_demand_met_day_mw",
    "time of maximum demand met": "time_of_max_demand_met",
}
GRID_REGIONAL_METRICS = set(GRID_REGIONAL_LABELS.values()) | {"evening_peak_demand_met_mw"}
GRID_STATE_HEADERS = (
    "Max.Demand Met during the day (MW)",
    "Shortage during maximum Demand (MW)",
    "Energy Met (MU)",
    "Drawal Schedule (MU)",
    "OD(+)/UD(-) (MU)",
    "Max OD (MW)",
    "Energy Shortage (MU)",
)
MONTHS = {
    name.casefold(): number
    for number, name in enumerate(
        (
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ),
        1,
    )
}


def sha256_file(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _parse_number(token: str | None) -> float | None:
    if token is None:
        return None
    value = token.strip().replace(",", "")
    if not value or value in {"-", "#", "*"}:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _grid_regional_metric(label: str) -> str | None:
    normalized = " ".join(label.casefold().split())
    if normalized.startswith("demand met during evening peak hrs"):
        return "evening_peak_demand_met_mw"
    return GRID_REGIONAL_LABELS.get(normalized)


def _english_labels(source_cell: str | None) -> list[str]:
    """Keep source labels, using the English side of bilingual rows when present."""
    labels: list[str] = []
    pending = False
    for raw_line in (source_cell or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if "/" in line:
            english = line.rsplit("/", 1)[1].strip()
            labels.append(english)
            pending = not bool(english)
        elif pending:
            labels[-1] = f"{labels[-1]} {line}".strip()
            pending = False
        elif line.casefold() == "others":
            labels.append(line)
        elif not labels:
            labels.append(line)
        else:
            # Wrapped English continuation in a source cell.
            labels[-1] = f"{labels[-1]} {line}".strip()
    return [label.rstrip("#* ").strip() for label in labels]


def _cea_region_code(label: str | None) -> str | None:
    if label is None:
        return None
    normalized = label.casefold().replace("-", " ")
    for phrase, code in (
        ("north eastern region", "NER"),
        ("northern region", "NR"),
        ("western region", "WR"),
        ("southern region", "SR"),
        ("eastern region", "ER"),
    ):
        if phrase in normalized:
            return code
    return None


def _cell_lines(cell: str | None) -> list[str]:
    return [line.strip() for line in (cell or "").splitlines()]


def _repair_adjacent_merged_values(value_cells: list[list[str]]) -> list[list[str]]:
    """Split two numeric columns that PDF table geometry placed in one cell."""
    repaired = [list(values) for values in value_cells]
    for index in range(len(repaired) - 1):
        if repaired[index] and not repaired[index + 1]:
            pairs = [line.split() for line in repaired[index]]
            if pairs and all(len(pair) == 2 for pair in pairs):
                repaired[index] = [pair[0] for pair in pairs]
                repaired[index + 1] = [pair[1] for pair in pairs]
    return repaired


def _cea_expected_type(path: Path) -> tuple[str, date]:
    match = re.fullmatch(r"Power_Supply_Position_(Energy|Peak)_(\d{4})-(\d{2})\.pdf", path.name)
    if not match:
        raise ValueError(f"Unexpected CEA report filename: {path.name}")
    kind, year, month = match.groups()
    return kind.casefold(), date(int(year), int(month), 1)


def _find_cea_table(pdf: pdfplumber.PDF, expected_kind: str):
    required = (
        ("energy requirement", "energy supplied", "energy not supplied")
        if expected_kind == "energy"
        else ("peak demand", "peak met", "demand not met")
    )
    for page_number, page in enumerate(pdf.pages, 1):
        for table_number, table in enumerate(page.extract_tables() or [], 1):
            text = " ".join(str(cell or "") for row in table[:4] for cell in row).casefold()
            if all(term in text for term in required):
                return page_number, table_number, table
    return None


def _extract_cea_file(path: Path) -> tuple[list[dict], dict]:
    kind, period = _cea_expected_type(path)
    digest = sha256_file(path)
    file_rows: list[dict] = []
    with pdfplumber.open(path) as pdf:
        target = _find_cea_table(pdf, kind)
        if target is None:
            opposite = _find_cea_table(pdf, "energy" if kind == "peak" else "peak")
            return [], {
                "filename": path.name,
                "sha256": digest,
                "status": "wrong_report_type" if opposite else "table_not_found",
                "page_count": len(pdf.pages),
                "expected_type": kind,
            }
        page_number, table_number, table = target
        metric_names = CEA_ENERGY_METRICS if kind == "energy" else CEA_PEAK_METRICS
        header_json = json.dumps(table[:2], ensure_ascii=False)
        data_group = 0
        extraction_warnings: list[str] = []
        grouped_rows: list[tuple[str, list[list[str]]]] = []
        for row in table:
            if not row:
                continue
            label_text = str(row[0] or "").strip()
            value_cells = _repair_adjacent_merged_values([_cell_lines(cell) for cell in row[1:]])
            if label_text:
                grouped_rows.append((label_text, value_cells))
            elif grouped_rows and any(value_cells):
                # Some PDF rows visually continue a label/value group after page layout
                # reconstruction; append those numeric fragments without changing values.
                prior_label, prior_cells = grouped_rows[-1]
                grouped_rows[-1] = (
                    prior_label,
                    [old + new for old, new in zip(prior_cells, value_cells, strict=True)],
                )
        for label_text, value_cells in grouped_rows:
            labels = _english_labels(label_text)
            nonempty = [(i, values) for i, values in enumerate(value_cells, 1) if values]
            if not labels or not nonempty:
                continue
            lengths = {len(values) for _, values in nonempty}
            if len(lengths) != 1:
                if any(
                    _parse_number(value) is not None for _, values in nonempty for value in values
                ):
                    extraction_warnings.append("numeric row cells have differing line counts")
                continue
            value_count = lengths.pop()
            if len(labels) != value_count:
                if any(
                    _parse_number(value) is not None for _, values in nonempty for value in values
                ):
                    extraction_warnings.append(
                        "numeric row label/value mismatch "
                        f"({len(labels)} labels, {value_count} values)"
                    )
                continue
            metric_width = len(nonempty)
            if metric_width not in {4, 8}:
                if any(
                    _parse_number(value) is not None for _, values in nonempty for value in values
                ):
                    extraction_warnings.append(f"unexpected numeric metric width {metric_width}")
                continue
            basis_names = ("month",) if metric_width == 4 else ("month", "fytd")
            # Ignore header-like rows that happen to align but contain no numbers.
            if not any(
                _parse_number(value) is not None for _, values in nonempty for value in values
            ):
                continue
            data_group += 1
            region_group = next(
                (item for item in reversed(labels) if "region" in item.casefold()), None
            )
            for observation_index, label in enumerate(labels):
                scope = (
                    "all_india"
                    if "all india" in label.casefold()
                    else "region"
                    if "region" in label.casefold()
                    else "source_entity"
                )
                for basis_index, basis in enumerate(basis_names):
                    raw_values = [
                        values[observation_index]
                        for _, values in nonempty[basis_index * 4 : (basis_index + 1) * 4]
                    ]
                    parsed = [_parse_number(value) for value in raw_values]
                    record = {
                        "report_type": kind,
                        "period_month": period,
                        "time_basis": basis,
                        "source_geography_label": label,
                        "source_region_label": region_group,
                        "source_region_code": _cea_region_code(region_group),
                        "geography_scope": scope,
                        "energy_requirement_mu_net": None,
                        "energy_supplied_mu_net": None,
                        "energy_not_supplied_mu_net": None,
                        "energy_not_supplied_pct": None,
                        "peak_demand_mw_net": None,
                        "peak_met_mw_net": None,
                        "demand_not_met_mw_net": None,
                        "demand_not_met_pct": None,
                        "source_header_json": header_json,
                        "source_values_json": json.dumps(raw_values, ensure_ascii=False),
                        "source_file": path.name,
                        "source_sha256": digest,
                        "source_page": page_number,
                        "source_table": table_number,
                        "source_group": data_group,
                        "extraction_method": "pdfplumber table extraction; source text retained",
                    }
                    for metric, value in zip(metric_names, parsed, strict=True):
                        record[metric] = value
                    file_rows.append(record)
    if not file_rows:
        raise ValueError(f"CEA target table contained no usable data rows: {path.name}")
    return file_rows, {
        "filename": path.name,
        "sha256": digest,
        "status": "extracted_with_warnings" if extraction_warnings else "extracted",
        "page_count": len(pdf.pages),
        "expected_type": kind,
        "extracted_rows": len(file_rows),
        "table_page": page_number,
        "table_number": table_number,
        "extraction_warning_count": len(extraction_warnings),
        "extraction_warnings": extraction_warnings,
    }


def extract_cea_reports(source_dir: str | Path = CEA_ROOT) -> tuple[pd.DataFrame, pd.DataFrame]:
    root = Path(source_dir).expanduser().resolve()
    metadata = json.loads((root / "source_metadata.json").read_text(encoding="utf-8"))
    expected_files = {entry["filename"]: entry for entry in metadata["files"]}
    actual_files = {path.name for path in root.glob("*.pdf")}
    if actual_files != set(expected_files):
        raise ValueError(
            f"CEA file inventory mismatch: missing={len(set(expected_files) - actual_files)}, "
            f"unexpected={len(actual_files - set(expected_files))}"
        )
    records: list[dict] = []
    results: list[dict] = []
    for filename in sorted(actual_files):
        path = root / filename
        digest = sha256_file(path)
        expected = expected_files[filename]
        if path.stat().st_size != expected["bytes"] or digest != expected["sha256"]:
            raise ValueError(f"CEA source integrity mismatch: {filename}")
        extracted, result = _extract_cea_file(path)
        records.extend(extracted)
        results.append(result)
    return pd.DataFrame(records), pd.DataFrame(results)


def _source_date_from_filename(path: Path) -> date:
    match = re.match(r"(\d{2})\.(\d{2})\.(\d{2})_", path.name)
    if not match:
        raise ValueError(f"Cannot parse Grid-India report date from {path.name}")
    day, month, year = (int(value) for value in match.groups())
    return date(2000 + year, month, day)


def _reporting_date(token: str) -> date:
    return datetime.strptime(token.strip(), "%d-%b-%Y").date()


def _canonical_grid_row(
    *,
    report_date: date,
    path: Path,
    file_hash: str,
    source_format: str,
    region_label: str | None,
    entity_label: str,
    geography_scope: str,
    metrics: dict[str, float | str | None],
    source_headers: list[str],
    source_values: list[str],
    source_sheet: str,
    source_row: int,
    source_page: int | None,
    reporting_date_evidence: str = "source report date; previous-day heading",
) -> dict:
    previous_day_text = report_date.isoformat()
    return {
        "obs_date": report_date,
        "date_of_reporting": report_date + timedelta(days=1),
        "region_source_label": region_label,
        "entity_source_label": entity_label,
        "geography_scope": geography_scope,
        "evening_peak_demand_met_mw": None,
        "peak_shortage_mw": None,
        "energy_met_mu": None,
        "energy_shortage_mu": None,
        "max_demand_met_day_mw": None,
        "time_of_max_demand_met": None,
        "state_shortage_during_max_demand_mw": None,
        "state_drawal_schedule_mu": None,
        "state_od_ud_mu": None,
        "state_max_od_mw": None,
        "source_headers_json": json.dumps(source_headers, ensure_ascii=False),
        "source_values_json": json.dumps(source_values, ensure_ascii=False),
        "source_file": path.name,
        "source_format": source_format,
        "source_sha256": file_hash,
        "source_sheet": source_sheet,
        "source_row": source_row,
        "source_page": source_page,
        "reported_for_previous_day": True,
        "reporting_date_evidence": reporting_date_evidence,
        "extraction_method": (
            f"{source_format} MOP_E/table extraction; report date parsed from source"
        ),
        "source_observation_date_text": previous_day_text,
        **metrics,
    }


def _parse_grid_workbook(path: Path, expected_hash: str) -> list[dict]:
    workbook = xlrd.open_workbook(str(path), on_demand=True)
    if "MOP_E" not in workbook.sheet_names():
        raise ValueError(f"Grid-India workbook lacks MOP_E: {path.name}")
    sheet = workbook.sheet_by_name("MOP_E")
    rows = [sheet.row_values(i) for i in range(sheet.nrows)]
    date_text = next(
        (
            str(cell).strip()
            for row in rows[:6]
            for cell in row
            if re.fullmatch(r"\d{1,2}-[A-Za-z]{3}-\d{4}", str(cell).strip())
        ),
        None,
    )
    if "previous day" not in str(rows[2][0]).casefold():
        raise ValueError(f"Grid-India date semantics changed in {path.name}")
    obs_date = _source_date_from_filename(path)
    reporting_day = _reporting_date(date_text) if date_text else obs_date + timedelta(days=1)
    if reporting_day - timedelta(days=1) != obs_date:
        raise ValueError(f"Grid-India filename/report date mismatch: {path.name}")

    region_header_index = next(
        (
            i
            for i, row in enumerate(rows)
            if tuple(str(value).strip() for value in row[2:8]) == REGIONS
        ),
        None,
    )
    if region_header_index is None:
        raise ValueError(f"Grid-India regional headings changed in {path.name}")
    region_rows: list[dict] = []
    for row_index in range(region_header_index + 1, len(rows)):
        label = str(rows[row_index][0]).strip()
        if label.casefold().startswith("b."):
            break
        canonical = _grid_regional_metric(label)
        if not canonical:
            continue
        for col_index, geography in enumerate(REGIONS, 2):
            raw_value = rows[row_index][col_index]
            value = (
                str(raw_value).strip()
                if canonical == "time_of_max_demand_met" and str(raw_value).strip()
                else None
                if str(raw_value).strip() in {"", "-"}
                else _parse_number(str(raw_value))
            )
            metric: dict[str, float | str | None] = {canonical: value}
            region_rows.append(
                _canonical_grid_row(
                    report_date=obs_date,
                    path=path,
                    file_hash=expected_hash,
                    source_format="XLS",
                    region_label=None if geography == "TOTAL" else geography,
                    entity_label=geography,
                    geography_scope="national" if geography == "TOTAL" else "region",
                    metrics=metric,
                    source_headers=[label],
                    source_values=[str(raw_value)],
                    source_sheet="MOP_E",
                    source_row=row_index + 1,
                    source_page=None,
                    reporting_date_evidence=(
                        "Date of Reporting field"
                        if date_text
                        else "filename date plus Report for previous day heading"
                    ),
                )
            )

    state_header_index = next(
        (
            i
            for i, row in enumerate(rows)
            if str(row[0]).strip().casefold().startswith("region")
            and str(row[1]).strip().casefold() == "states"
            and "max.demand" in " ".join(str(value) for value in row).casefold()
        ),
        None,
    )
    if state_header_index is None:
        # The workbook has a two-row header; allow the exact second-line header variant.
        state_header_index = next(
            (i for i, row in enumerate(rows) if str(row[1]).strip().casefold() == "states"),
            None,
        )
    if state_header_index is None:
        raise ValueError(f"Grid-India state table header missing: {path.name}")
    header = rows[state_header_index]
    preceding_header = rows[state_header_index - 1] if state_header_index > 0 else header
    source_headers = [
        " ".join(
            part for part in (str(preceding_header[i]).strip(), str(header[i]).strip()) if part
        )
        for i in range(2, 9)
    ]
    normalized_headers = tuple(" ".join(h.casefold().split()) for h in source_headers)
    expected_headers = tuple(" ".join(h.casefold().split()) for h in GRID_STATE_HEADERS)
    if normalized_headers != expected_headers:
        raise ValueError(f"Grid-India state metric headers changed: {path.name}")
    current_region = None
    state_rows: list[dict] = []
    started = False
    for row_index in range(state_header_index + 1, len(rows)):
        row = rows[row_index]
        label = str(row[1]).strip()
        if not label:
            if started:
                break
            continue
        raw_metric_values = [str(value).strip() for value in row[2:9]]
        if not any(raw_metric_values):
            continue
        if row[0] and str(row[0]).strip() not in {"Region", ""}:
            current_region = str(row[0]).strip()
        started = True
        values = [_parse_number(value) for value in raw_metric_values]
        if len(values) != 7:
            raise ValueError(f"Grid-India state metric width changed: {path.name}")
        metric = {
            "max_demand_met_day_mw": values[0],
            "state_shortage_during_max_demand_mw": values[1],
            "energy_met_mu": values[2],
            "state_drawal_schedule_mu": values[3],
            "state_od_ud_mu": values[4],
            "state_max_od_mw": values[5],
            "energy_shortage_mu": values[6],
        }
        state_rows.append(
            _canonical_grid_row(
                report_date=obs_date,
                path=path,
                file_hash=expected_hash,
                source_format="XLS",
                region_label=current_region,
                entity_label=label,
                geography_scope="source_entity",
                metrics=metric,
                source_headers=source_headers,
                source_values=raw_metric_values,
                source_sheet="MOP_E",
                source_row=row_index + 1,
                source_page=None,
                reporting_date_evidence=(
                    "Date of Reporting field"
                    if date_text
                    else "filename date plus Report for previous day heading"
                ),
            )
        )
    required_metrics = GRID_REGIONAL_METRICS
    found_metrics = {
        key
        for record in region_rows
        for key, value in record.items()
        if key in required_metrics and value is not None
    }
    if found_metrics != required_metrics or not state_rows:
        raise ValueError(
            f"Grid-India required MOP_E metrics incomplete: {path.name}; "
            f"missing={sorted(required_metrics - found_metrics)}, state_rows={len(state_rows)}"
        )
    workbook.release_resources()
    return region_rows + state_rows


def extract_grid_xls(source_dir: str | Path = GRID_ROOT) -> tuple[pd.DataFrame, pd.DataFrame]:
    root = Path(source_dir).expanduser().resolve()
    metadata = json.loads((root / "source_metadata.json").read_text(encoding="utf-8"))
    entries = {
        entry["path"]: entry
        for entry in metadata["files"]
        if Path(entry["path"]).suffix.casefold() == ".xls"
    }
    actual = {
        path.relative_to(ROOT).as_posix(): path
        for path in root.rglob("*")
        if path.is_file() and path.suffix.casefold() == ".xls"
    }
    if set(entries) != set(actual):
        raise ValueError(
            f"Grid-India XLS inventory mismatch: missing={len(set(entries) - set(actual))}, "
            f"unexpected={len(set(actual) - set(entries))}"
        )
    records: list[dict] = []
    inventory: list[dict] = []
    for relative_path in sorted(actual):
        path = actual[relative_path]
        metadata_row = entries[relative_path]
        digest = sha256_file(path)
        if digest != metadata_row["sha256"] or path.stat().st_size != metadata_row["bytes"]:
            raise ValueError(f"Grid-India workbook integrity mismatch: {path.name}")
        extracted = _parse_grid_workbook(path, digest)
        records.extend(extracted)
        inventory.append(
            {
                "filename": path.name,
                "relative_path": relative_path,
                "sha256": digest,
                "status": "extracted",
                "record_count": len(extracted),
                "observation_date": extracted[0]["obs_date"].isoformat(),
                "reporting_date": extracted[0]["date_of_reporting"].isoformat(),
            }
        )
    return pd.DataFrame(records), pd.DataFrame(inventory)


def extract_grid_pdfs(source_dir: str | Path = GRID_ROOT) -> pd.DataFrame:
    """Extract the same MOP_E measures from acquired PDF samples for parity/audit."""
    root = Path(source_dir).expanduser().resolve()
    metadata = json.loads((root / "source_metadata.json").read_text(encoding="utf-8"))
    entries = {
        entry["path"]: entry for entry in metadata["files"] if entry["path"].endswith(".pdf")
    }
    records: list[dict] = []
    for relative_path, expected in sorted(entries.items()):
        path = ROOT / relative_path
        digest = sha256_file(path)
        if digest != expected["sha256"] or path.stat().st_size != expected["bytes"]:
            raise ValueError(f"Grid-India PDF integrity mismatch: {path.name}")
        with pdfplumber.open(path) as pdf:
            full_text = "\n".join(page.extract_text() or "" for page in pdf.pages)
            date_match = re.search(r"Date of Reporting:\s*(\d{1,2}-[A-Za-z]{3}-\d{4})", full_text)
            if not date_match:
                raise ValueError(f"Grid-India PDF reporting date missing: {path.name}")
            reporting_day = _reporting_date(date_match.group(1))
            obs_date = reporting_day - timedelta(days=1)
            if obs_date != _source_date_from_filename(path):
                raise ValueError(f"Grid-India PDF filename/report date mismatch: {path.name}")
            page_number = next(
                (
                    i
                    for i, page in enumerate(pdf.pages, 1)
                    if "Power Supply Position at All India and Regional level"
                    in (page.extract_text() or "")
                ),
                None,
            )
            if page_number is None:
                raise ValueError(f"Grid-India PDF MOP_E summary page missing: {path.name}")
            page = pdf.pages[page_number - 1]
            tables = page.extract_tables() or []
            summary_table = next(
                (
                    table
                    for table in tables
                    if table and tuple(str(v).strip() for v in table[0][1:7]) == REGIONS
                ),
                None,
            )
            if summary_table is None:
                raise ValueError(f"Grid-India PDF regional table not found: {path.name}")
            regional_found = set()
            for row_index, row in enumerate(summary_table[1:], 2):
                label = str(row[0] or "").replace("\n", " ").strip()
                canonical = _grid_regional_metric(label)
                if not canonical:
                    continue
                regional_found.add(canonical)
                for region, raw_value in zip(REGIONS, row[1:7], strict=True):
                    value = (
                        str(raw_value).strip()
                        if canonical == "time_of_max_demand_met" and str(raw_value).strip()
                        else _parse_number(str(raw_value))
                    )
                    records.append(
                        _canonical_grid_row(
                            report_date=obs_date,
                            path=path,
                            file_hash=digest,
                            source_format="PDF",
                            region_label=None if region == "TOTAL" else region,
                            entity_label=region,
                            geography_scope="national" if region == "TOTAL" else "region",
                            metrics={canonical: value},
                            source_headers=[label],
                            source_values=[str(raw_value)],
                            source_sheet="MOP_E",
                            source_row=row_index,
                            source_page=page_number,
                            reporting_date_evidence=(
                                "PDF Date of Reporting field; previous-day heading"
                            ),
                        )
                    )
            if regional_found != GRID_REGIONAL_METRICS:
                raise ValueError(f"Grid-India PDF regional metrics incomplete: {path.name}")
            state_table = next(
                (
                    table
                    for table in tables
                    if table
                    and len(table[0]) >= 9
                    and "states" in " ".join(str(v or "") for v in table[0]).casefold()
                    and "max.demand" in " ".join(str(v or "") for v in table[0]).casefold()
                ),
                None,
            )
            if state_table is None:
                raise ValueError(f"Grid-India PDF state table not found: {path.name}")
            pdf_headers = tuple(
                " ".join(str(value or "").casefold().split()) for value in state_table[0][2:9]
            )
            expected_state_headers = tuple(
                " ".join(h.casefold().split()) for h in GRID_STATE_HEADERS
            )
            if pdf_headers != expected_state_headers:
                raise ValueError(f"Grid-India PDF state metric headers changed: {path.name}")
            current_region = None
            for row_index, row in enumerate(state_table[1:], 2):
                label = str(row[1] or "").strip()
                raw_values = [str(value or "").strip() for value in row[2:9]]
                if not label or len(raw_values) != 7:
                    continue
                if row[0]:
                    current_region = str(row[0]).strip()
                values = [_parse_number(value) for value in raw_values]
                metrics = {
                    "max_demand_met_day_mw": values[0],
                    "state_shortage_during_max_demand_mw": values[1],
                    "energy_met_mu": values[2],
                    "state_drawal_schedule_mu": values[3],
                    "state_od_ud_mu": values[4],
                    "state_max_od_mw": values[5],
                    "energy_shortage_mu": values[6],
                }
                records.append(
                    _canonical_grid_row(
                        report_date=obs_date,
                        path=path,
                        file_hash=digest,
                        source_format="PDF",
                        region_label=current_region,
                        entity_label=label,
                        geography_scope="source_entity",
                        metrics=metrics,
                        source_headers=[str(value or "") for value in state_table[0]],
                        source_values=raw_values,
                        source_sheet="MOP_E",
                        source_row=row_index,
                        source_page=page_number,
                        reporting_date_evidence="PDF Date of Reporting field; previous-day heading",
                    )
                )
    return pd.DataFrame(records)


def consolidate_power_reports(
    con: duckdb.DuckDBPyConnection,
    *,
    cea_dir: str | Path = CEA_ROOT,
    grid_dir: str | Path = GRID_ROOT,
) -> tuple[int, int]:
    """Create reproducible extracted tables in an existing analytics DuckDB."""
    cea, cea_inventory = extract_cea_reports(cea_dir)
    grid_xls, grid_inventory = extract_grid_xls(grid_dir)
    grid_pdf = extract_grid_pdfs(grid_dir)
    grid = pd.concat([grid_xls, grid_pdf], ignore_index=True)
    for table_name, frame in ((CEA_TABLE, cea), (GRID_TABLE, grid)):
        existing = con.execute(
            "select count(*) from information_schema.tables "
            "where table_schema='raw' and table_name=?",
            [table_name],
        ).fetchall()[0][0]
        if existing:
            con.register("_candidate", frame)
            mismatch = con.execute(
                f"select count(*) from ((select * from raw.{table_name} "
                "except all select * from _candidate) "
                f"union all (select * from _candidate except all select * from raw.{table_name}))"
            ).fetchall()[0][0]
            con.unregister("_candidate")
            if mismatch:
                raise FileExistsError(
                    f"Existing raw.{table_name} differs from reproducible extraction"
                )
        else:
            con.register("_candidate", frame)
            con.execute(f"create table raw.{table_name} as select * from _candidate")
            con.unregister("_candidate")
    cea_manifest = {
        "source": "CEA monthly Power Supply Position reports",
        "files": cea_inventory.to_dict(orient="records"),
        "row_count": len(cea),
        "failed_files": cea_inventory.loc[
            cea_inventory["status"] != "extracted", "filename"
        ].tolist(),
        "warning_files": cea_inventory.loc[
            cea_inventory["status"] == "extracted_with_warnings", "filename"
        ].tolist(),
        "region_code_mapping": {
            "Northern Region": "NR",
            "Western Region": "WR",
            "Southern Region": "SR",
            "Eastern Region": "ER",
            "North-Eastern Region": "NER",
        },
        "preserved_bases": sorted(cea["time_basis"].dropna().unique().tolist()),
    }
    Path(cea_dir, "extraction_validation_manifest.json").write_text(
        json.dumps(cea_manifest, indent=2, default=str) + "\n", encoding="utf-8"
    )
    grid_manifest = {
        "source": "Grid-India MOP_E daily power supply position reports",
        "xls_files": grid_inventory.to_dict(orient="records"),
        "xls_file_count": len(grid_inventory),
        "pdf_file_count": int(grid_pdf["source_file"].nunique()),
        "xls_row_count": len(grid_xls),
        "pdf_row_count": len(grid_pdf),
        "combined_row_count": len(grid),
        "pdf_only_dates": sorted(
            set(pd.to_datetime(grid_pdf["obs_date"]).dt.date)
            - set(pd.to_datetime(grid_xls["obs_date"]).dt.date)
        ),
        "shared_pdf_xls_dates": sorted(
            set(pd.to_datetime(grid_pdf["obs_date"]).dt.date)
            & set(pd.to_datetime(grid_xls["obs_date"]).dt.date)
        ),
    }
    catalog_xls_dates: set[str] = set()
    catalog_pdf_dates: set[str] = set()
    for catalog_path in (Path(grid_dir).expanduser().resolve() / "catalog").glob("*.json"):
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        for item in catalog.get("retData", []):
            title_match = re.match(r"(\d{2}\.\d{2}\.\d{2})_", item.get("Title_", ""))
            if title_match is None:
                continue
            observation_date = datetime.strptime(title_match.group(1), "%d.%m.%y").date()
            if observation_date.year != 2025:
                continue
            extension = Path(item.get("FilePath", "")).suffix.casefold()
            if extension == ".xls":
                catalog_xls_dates.add(observation_date.isoformat())
            elif extension == ".pdf":
                catalog_pdf_dates.add(observation_date.isoformat())
    local_xls_dates = set(pd.to_datetime(grid_xls["obs_date"]).dt.strftime("%Y-%m-%d"))
    local_pdf_dates = set(pd.to_datetime(grid_pdf["obs_date"]).dt.strftime("%Y-%m-%d"))
    catalog_report_dates = catalog_xls_dates | catalog_pdf_dates
    local_report_dates = local_xls_dates | local_pdf_dates
    grid_manifest["catalog_coverage_2025"] = {
        "catalog_xls_date_count": len(catalog_xls_dates),
        "local_xls_date_count": len(local_xls_dates),
        "catalog_pdf_date_count": len(catalog_pdf_dates),
        "local_pdf_date_count": len(local_pdf_dates),
        "catalog_unique_report_date_count": len(catalog_report_dates),
        "local_unique_report_date_count": len(local_report_dates),
        "catalog_dates_without_local_xls": sorted(catalog_xls_dates - local_xls_dates),
        "catalog_dates_without_any_local_report": sorted(catalog_report_dates - local_report_dates),
        "local_pdf_only_dates": sorted(local_pdf_dates - local_xls_dates),
    }
    Path(grid_dir, "extraction_validation_manifest.json").write_text(
        json.dumps(grid_manifest, indent=2, default=str) + "\n", encoding="utf-8"
    )

    # Prefer XLS where a sampled PDF duplicates it; use the PDF for its distinct day.
    regional = grid.loc[
        (grid["geography_scope"] == "region") & grid["energy_met_mu"].notna()
    ].copy()
    regional["source_rank"] = regional["source_format"].map({"XLS": 0, "PDF": 1})
    regional = regional.sort_values("source_rank").drop_duplicates(
        ["obs_date", "region_source_label"], keep="first"
    )
    regional["month"] = pd.to_datetime(regional["obs_date"]).dt.to_period("M")
    monthly_grid = regional.groupby(["month", "region_source_label"], as_index=False).agg(
        grid_energy_met_mu=("energy_met_mu", "sum"),
        observed_days=("obs_date", "nunique"),
    )
    monthly_grid["days_in_month"] = monthly_grid["month"].map(lambda value: value.days_in_month)
    monthly_grid["complete_daily_coverage"] = (
        monthly_grid["observed_days"] == monthly_grid["days_in_month"]
    )
    monthly_cea = cea.loc[
        (cea["report_type"] == "energy")
        & (cea["time_basis"] == "month")
        & (cea["geography_scope"] == "region")
        & cea["source_region_code"].notna()
    ].copy()
    monthly_cea["month"] = pd.to_datetime(monthly_cea["period_month"]).dt.to_period("M")
    monthly_cea = monthly_cea.drop_duplicates(["month", "source_region_code"])[
        ["month", "source_region_code", "energy_supplied_mu_net"]
    ]
    comparison = monthly_grid.merge(
        monthly_cea,
        left_on=["month", "region_source_label"],
        right_on=["month", "source_region_code"],
        how="left",
        validate="many_to_one",
    )
    comparison["difference_mu"] = (
        comparison["grid_energy_met_mu"] - comparison["energy_supplied_mu_net"]
    )
    comparison["difference_pct_of_cea"] = (
        comparison["difference_mu"] / comparison["energy_supplied_mu_net"] * 100
    )
    comparison["acceptance_within_2pct"] = comparison["difference_pct_of_cea"].abs() <= 2
    comparison["eligible_for_monthly_test"] = (
        comparison["complete_daily_coverage"] & comparison["energy_supplied_mu_net"].notna()
    )
    comparison_path = Path(grid_dir) / "cea_monthly_reconciliation.csv"
    comparison.to_csv(comparison_path, index=False)

    parity_records: list[dict] = []
    pdf_xls = grid_pdf.loc[grid_pdf["obs_date"].isin(grid_xls["obs_date"])]
    metric_columns = [
        "evening_peak_demand_met_mw",
        "peak_shortage_mw",
        "energy_met_mu",
        "energy_shortage_mu",
        "max_demand_met_day_mw",
        "state_shortage_during_max_demand_mw",
        "state_drawal_schedule_mu",
        "state_od_ud_mu",
        "state_max_od_mw",
    ]
    source_value_index = {
        "max_demand_met_day_mw": 0,
        "state_shortage_during_max_demand_mw": 1,
        "energy_met_mu": 2,
        "state_drawal_schedule_mu": 3,
        "state_od_ud_mu": 4,
        "state_max_od_mw": 5,
        "energy_shortage_mu": 6,
    }
    join_keys = ["obs_date", "entity_source_label", "geography_scope"]
    for (obs_date, entity, scope), pdf_group in pdf_xls.groupby(join_keys, dropna=False):
        xls_group = grid_xls.loc[
            (grid_xls["obs_date"] == obs_date)
            & (grid_xls["entity_source_label"] == entity)
            & (grid_xls["geography_scope"] == scope)
        ]
        if xls_group.empty:
            continue
        for metric in metric_columns:
            pdf_values = pdf_group.loc[pdf_group[metric].notna()]
            xls_values = xls_group.loc[xls_group[metric].notna()]
            pdf_row = pdf_values.iloc[0] if not pdf_values.empty else None
            xls_row = xls_values.iloc[0] if not xls_values.empty else None
            pdf_value = pdf_row[metric] if pdf_row is not None else None
            xls_value = xls_row[metric] if xls_row is not None else None
            if pd.notna(pdf_value) and pd.notna(xls_value):
                raw_index = source_value_index.get(metric, 0) if scope == "source_entity" else 0
                pdf_raw = json.loads(pdf_row["source_values_json"])[raw_index]
                xls_raw = json.loads(xls_row["source_values_json"])[raw_index]
                decimal_match = re.search(r"\.(\d+)", pdf_raw.replace(",", ""))
                pdf_resolution = 10 ** -(len(decimal_match.group(1)) if decimal_match else 0)
                rounding_tolerance = pdf_resolution / 2
                parity_records.append(
                    {
                        "obs_date": pd.Timestamp(obs_date).date().isoformat(),
                        "entity_source_label": entity,
                        "geography_scope": scope,
                        "metric": metric,
                        "pdf_value": pdf_value,
                        "xls_value": xls_value,
                        "pdf_raw_value": pdf_raw,
                        "xls_raw_value": xls_raw,
                        "difference": pdf_value - xls_value,
                        "pdf_rounding_tolerance": rounding_tolerance,
                        "within_pdf_display_rounding": bool(
                            abs(pdf_value - xls_value) <= rounding_tolerance + 1e-10
                        ),
                    }
                )
    pd.DataFrame(parity_records).to_csv(Path(grid_dir) / "pdf_xls_parity.csv", index=False)
    return len(cea), len(grid)
