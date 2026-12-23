"""Generate ``docs/data_manifest.json`` with SHA-256 digests and raw-input provenance.

Committed under ``docs/`` (not ``data/``) because ``.gitignore`` and pre-commit hooks
intentionally exclude ``^data/`` to prevent microdata leaks.

Usage: .venv/bin/python -m tools.build_manifest
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "docs" / "data_manifest.json"

TRACKED_ARTIFACT_PATHS: tuple[str, ...] = (
    "web/public/data/snapshot.json",
    "web/public/data/district_snapshot.json",
    "web/public/data/india_districts.json",
    "web/public/data/india_district_states.json",
    "dbt/seeds/tus_2024_published.csv",
    "dbt/seeds/benchmarks_official.csv",
    "data/fixtures/SYN_CPERV1.txt",
    "data/fixtures/SYN_CHHV1.txt",
    "data/fixtures/truth_strata.csv",
    "data/fixtures/meta.json",
    "docs/claims_register.csv",
)

RAW_INPUT_SPECS: tuple[dict[str, Any], ...] = (
    {
        "id": "plfs_2025",
        "source": "PLFS 2025 person/household CSV + layout + references",
        "path": "data/raw/plfs/Data_in_CSV/cperv12025.csv",
        "period": "Calendar 2025 (national)",
        "redistribution_policy": "no_redistribution_microdata",
        # Do not even inspect this path: the presence, size, and digest of
        # restricted unit records must not enter the distributable manifest.
        "manifest_status": "excluded_from_archive",
        "retrieval_note": (
            "Restricted unit-level microdata; excluded from archive and manifest metadata."
        ),
    },
    {
        "id": "nasa_power_daily",
        "source": "NASA POWER daily meteorology",
        "path": "data/raw/nasa_power",
        "period": "Daily 2010-01-01 to 2026-03-31",
        "redistribution_policy": "open_reproducible_api",
        "retrieval_note": (
            "NASA POWER regional daily API (AG community, LST, 935 JSON tiles, 3,651 unique "
            "grid cells, 21.67M cell-days)."
        ),
    },
    {
        "id": "worldpop_2020",
        "source": "WorldPop India 2020 constrained population counts",
        "path": "data/raw/worldpop/ind_ppp_2020_constrained.tif",
        "period": "2020 (EPSG:4326, 3 arc-sec)",
        "redistribution_policy": "open_cc_by_4",
        "retrieval_note": (
            "WorldPop constrained 100 m people-per-pixel counts (hub.worldpop.org id=49804; "
            "area-weighted state total 1.408B)."
        ),
    },
    {
        "id": "geoboundaries_adm2_2021",
        "source": "geoBoundaries India ADM2 2021",
        "path": "data/raw/geoboundaries/IND_ADM2_2021/geoBoundaries-IND-ADM2.geojson",
        "period": "2021 boundary vintage (build 2023-12-12)",
        "redistribution_policy": "odbl_1_0_share_alike",
        "retrieval_note": (
            "geoBoundaries IND-ADM2-76128533 (735 source features including 1 unlabeled Ladakh "
            "polygon); retain ODbL 1.0 attribution."
        ),
    },
    {
        "id": "lgd_districts",
        "source": "LGD districts master (data.gov.in)",
        "path": "data/raw/lgd/ogd_districts_accessed_2026-11-08/lgd_districts.csv",
        "period": "Accessed 2026-11-08",
        "redistribution_policy": "open_govt_data_india",
        "retrieval_note": (
            "Local Government Directory district master (785 rows, 36 states/UTs) used for "
            "district-to-state resolution."
        ),
    },
    {
        "id": "mgnrega_fy2025_26",
        "source": "MGNREGA District-wise Data at a Glance (FY 2025-26)",
        "path": "data/raw/mgnrega",
        "period": "FY 2025-26 (Apr 2025 to Mar 2026)",
        "redistribution_policy": "open_govt_data_india_partial",
        "retrieval_note": (
            "Per-state CSVs from data.gov.in; partial coverage of 30 states/UTs and 555 "
            "districts (AP excluded as FY 2019-20; CG, MP, UP absent)."
        ),
    },
    {
        "id": "cea_psp_monthly_pdfs",
        "source": "CEA Power Supply Position monthly PDFs",
        "path": "data/raw/cea",
        "period": "Monthly Apr 2019 to Dec 2025",
        "redistribution_policy": "public_cea_reports",
        "retrieval_note": (
            "162 Energy/Peak regional PDFs (13,142 extracted records); Power_Supply_Position_"
            "Peak_2021-04.pdf is wrong_report_type and excluded."
        ),
    },
    {
        "id": "cea_state_energy_csv",
        "source": "CEA state energy requirement & availability CSV",
        "path": "data/raw/cea/energy_requirement_availability_2019_2023.csv",
        "period": "Monthly 2020-01 to 2023-06 (state level)",
        "redistribution_policy": "public_mirror_provenance_tbc",
        "reference_sha256_prefix": "9b99f405",
        "retrieval_note": (
            "India Data Portal CEA mirror (1,579 rows); units and actual-vs-anticipated basis "
            "remain to be confirmed."
        ),
    },
    {
        "id": "grid_india_psp_daily",
        "source": "Grid-India daily Power Supply Position (MOP_E)",
        "path": "data/raw/grid_india",
        "period": "Daily calendar 2025 (19 dates missing)",
        "redistribution_policy": "public_grid_india_reports",
        "retrieval_note": (
            "345 XLS workbooks + 3 readable PDFs from grid-india.in (25,875 XLS + 225 PDF rows)."
        ),
    },
    {
        "id": "tus_2024_published",
        "source": "MoSPI Time Use Survey 2024 published tables",
        "path": "data/raw/time_use_survey",
        "period": "Jan to Dec 2024 (age 6+ published tables)",
        "redistribution_policy": "public_mospi_tables",
        "retrieval_note": (
            "Published Statements 6.1 and 7.1 (666 rows transcribed to "
            "dbt/seeds/tus_2024_published.csv); unit microdata require catalog 236 access."
        ),
    },
)


def sha256_file(path: Path) -> str:
    """Compute hex SHA-256 digest of a file in streaming 1 MiB chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _hash_directory(directory: Path) -> tuple[int, int, str | None]:
    """Return (file_count, total_bytes, deterministic_sha256) for files under directory."""
    files = sorted(p for p in directory.rglob("*") if p.is_file())
    if not files:
        return 0, 0, None
    total_bytes = 0
    digest = hashlib.sha256()
    for file_path in files:
        rel = file_path.relative_to(directory).as_posix()
        size = file_path.stat().st_size
        total_bytes += size
        digest.update(f"{rel}:{size}:{sha256_file(file_path)}\n".encode())
    return len(files), total_bytes, digest.hexdigest()


def build_manifest(root: Path = ROOT) -> dict[str, Any]:
    """Build the full tracked-artifacts and raw-inputs data manifest."""
    tracked_artifacts: list[dict[str, Any]] = []
    for rel_path in TRACKED_ARTIFACT_PATHS:
        full_path = root / rel_path
        if full_path.is_file():
            tracked_artifacts.append(
                {
                    "path": rel_path,
                    "status": "present",
                    "bytes": full_path.stat().st_size,
                    "sha256": sha256_file(full_path),
                }
            )
        else:
            tracked_artifacts.append(
                {
                    "path": rel_path,
                    "status": "missing",
                    "bytes": None,
                    "sha256": None,
                }
            )

    raw_inputs: list[dict[str, Any]] = []
    for spec in RAW_INPUT_SPECS:
        entry: dict[str, Any] = {
            "id": spec["id"],
            "source": spec["source"],
            "path": spec["path"],
            "period": spec["period"],
            "redistribution_policy": spec["redistribution_policy"],
            "retrieval_note": spec["retrieval_note"],
        }
        if "reference_sha256_prefix" in spec:
            entry["reference_sha256_prefix"] = spec["reference_sha256_prefix"]

        if spec.get("manifest_status") == "excluded_from_archive":
            entry["status"] = "excluded_from_archive"
            entry["bytes"] = None
            entry["sha256"] = None
            raw_inputs.append(entry)
            continue

        target = root / spec["path"]
        if target.is_file():
            entry["status"] = "present_locally"
            entry["bytes"] = target.stat().st_size
            entry["sha256"] = sha256_file(target)
        elif target.is_dir():
            file_count, total_bytes, dir_sha = _hash_directory(target)
            if file_count > 0:
                entry["status"] = "present_locally"
                entry["file_count"] = file_count
                entry["bytes"] = total_bytes
                entry["sha256"] = dir_sha
            else:
                entry["status"] = "excluded_from_archive"
                entry["bytes"] = None
                entry["sha256"] = None
        else:
            entry["status"] = "excluded_from_archive"
            entry["bytes"] = None
            entry["sha256"] = None

        raw_inputs.append(entry)

    return {
        "schema_version": 1,
        "generated_on": date.today().isoformat(),
        "tracked_artifacts": tracked_artifacts,
        "raw_inputs": raw_inputs,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate docs/data_manifest.json with SHA-256 digests and provenance."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=ROOT,
        help="Repository root directory.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output manifest JSON path (default: docs/data_manifest.json).",
    )
    args = parser.parse_args(argv)

    manifest = build_manifest(root=args.root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    n_present = sum(1 for item in manifest["tracked_artifacts"] if item["status"] == "present")
    n_raw_local = sum(1 for item in manifest["raw_inputs"] if item["status"] == "present_locally")
    print(
        f"wrote {args.output} ({n_present}/{len(manifest['tracked_artifacts'])} tracked "
        f"artifacts present; {n_raw_local}/{len(manifest['raw_inputs'])} raw inputs present)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
