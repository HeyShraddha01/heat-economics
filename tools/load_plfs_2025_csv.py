"""Load the official PLFS 2025 person CSV to an external local DuckDB file."""

from __future__ import annotations

import argparse
from pathlib import Path

from ingest.load_duckdb import PLFS_2025_CSV_TABLE, connect, load_plfs_person_csv

ROOT = Path(__file__).resolve().parents[1]


def _outside_repository(path: Path, label: str) -> Path:
    resolved = path.expanduser().resolve()
    try:
        resolved.relative_to(ROOT)
    except ValueError:
        return resolved
    raise ValueError(f"{label} must be outside the repository")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--person-csv", required=True, help="External official cperv12025.csv path")
    parser.add_argument("--db", required=True, help="External DuckDB file path for local PLFS data")
    parser.add_argument("--chunksize", type=int, default=100_000)
    args = parser.parse_args()

    person_csv = _outside_repository(Path(args.person_csv), "PLFS CSV path")
    database = _outside_repository(Path(args.db), "DuckDB path")
    if not person_csv.is_file():
        raise FileNotFoundError("PLFS person CSV was not found at the supplied external path")
    if args.chunksize <= 0:
        raise ValueError("chunksize must be a positive integer")

    con = connect(database)
    try:
        rows = load_plfs_person_csv(con, person_csv, chunksize=args.chunksize)
    finally:
        con.close()
    print(f"loaded raw.{PLFS_2025_CSV_TABLE}: {rows} rows")


if __name__ == "__main__":
    main()
