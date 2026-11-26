"""CLI builder for the descriptive MGNREGA peak-vs-baseline seasonality mart (RQ4 / H2).

Reads ``mart_mgnrega_women_share_month`` from ``--mgnrega-db`` (default
``data/mgnrega_analytics.duckdb``), computes within-district peak-vs-baseline shifts via
``analysis.mgnrega_seasonality.compare_peak_vs_baseline``, and writes
``mart.mgnrega_heat_seasonality`` (plus an optional JSON summary).

Exits gracefully with a clear message if the local DuckDB file is not present.

Usage: .venv/bin/python -m tools.build_mgnrega_seasonality
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import duckdb
import pandas as pd

from analysis.mgnrega_seasonality import (
    DESCRIPTIVE_CAVEAT,
    compare_peak_vs_baseline,
    district_peak_vs_baseline,
)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MGNREGA_DB = ROOT / "data" / "mgnrega_analytics.duckdb"


def _parse_months(spec: str) -> tuple[int, ...]:
    months = tuple(int(tok.strip()) for tok in spec.split(",") if tok.strip())
    if not months or any(m < 1 or m > 12 for m in months):
        raise ValueError(f"Invalid month specification: {spec!r}")
    return months


def _locate_mart_table(con: duckdb.DuckDBPyConnection) -> str | None:
    rows = con.execute(
        """
        select table_schema, table_name
        from information_schema.tables
        where table_name = 'mart_mgnrega_women_share_month'
        """
    ).fetchall()
    if not rows:
        return None
    for schema, name in rows:
        if schema == "mart":
            return f"{schema}.{name}"
    schema, name = rows[0]
    return f"{schema}.{name}"


def load_mgnrega_mart(db_path: Path) -> pd.DataFrame:
    """Load ``mart_mgnrega_women_share_month`` with calendar month numbers (1..12)."""
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        table = _locate_mart_table(con)
        if table is None:
            raise LookupError(
                f"Table 'mart_mgnrega_women_share_month' not found in {db_path}. "
                "Run the MGNREGA dbt build first."
            )
        df = con.execute(f"select * from {table}").df()
    finally:
        con.close()

    # In the FY 2025-26 MGNREGA mart, month_num is fiscal-year order (1=April..12=March),
    # while month_start holds the calendar date. Convert to calendar month (1..12) when
    # month_start is present so (4,5,6) matches April-June and (1,2,3) matches Jan-Mar.
    if "month_start" in df.columns and df["month_start"].notna().all():
        df["month_num"] = pd.to_datetime(df["month_start"]).dt.month
    return df


def build_seasonality_mart(
    db_path: Path,
    *,
    peak_months: tuple[int, ...] = (4, 5, 6),
    baseline_months: tuple[int, ...] = (1, 2, 3),
    n_boot: int = 1000,
    seed: int = 0,
    output_json: Path | None = None,
) -> dict:
    """Compute seasonality metrics, write ``mart.mgnrega_heat_seasonality``, return summary."""
    df = load_mgnrega_mart(db_path)
    paired, _ = district_peak_vs_baseline(
        df, peak_months=peak_months, baseline_months=baseline_months
    )
    summary = compare_peak_vs_baseline(
        df,
        peak_months=peak_months,
        baseline_months=baseline_months,
        n_boot=n_boot,
        seed=seed,
    )

    if "state_name" in df.columns and "district_name_latest" in df.columns:
        labels = df[
            ["state_code", "district_code", "state_name", "district_name_latest"]
        ].drop_duplicates(subset=["state_code", "district_code"])
        paired = paired.merge(labels, on=["state_code", "district_code"], how="left")
    paired["caveat"] = DESCRIPTIVE_CAVEAT

    con = duckdb.connect(str(db_path))
    try:
        con.execute("create schema if not exists mart")
        con.register("_seasonality", paired)
        con.execute(
            "create or replace table mart.mgnrega_heat_seasonality as select * from _seasonality"
        )
        con.unregister("_seasonality")
    finally:
        con.close()

    if output_json is not None:
        output_json.parent.mkdir(parents=True, exist_ok=True)
        output_json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build descriptive MGNREGA peak-vs-baseline seasonality mart (RQ4 / H2)."
    )
    parser.add_argument(
        "--mgnrega-db",
        type=Path,
        default=DEFAULT_MGNREGA_DB,
        help="Path to the local MGNREGA DuckDB database.",
    )
    parser.add_argument(
        "--peak-months",
        default="4,5,6",
        help="Comma-separated calendar peak months (default: 4,5,6 for Apr-Jun).",
    )
    parser.add_argument(
        "--baseline-months",
        default="1,2,3",
        help="Comma-separated calendar baseline months (default: 1,2,3 for Jan-Mar).",
    )
    parser.add_argument("--n-boot", type=int, default=1000, help="Bootstrap resamples.")
    parser.add_argument("--seed", type=int, default=0, help="RNG seed for bootstrap CIs.")
    parser.add_argument(
        "--output-json",
        type=Path,
        default=None,
        help="Optional path to write the JSON summary.",
    )
    args = parser.parse_args(argv)

    if not args.mgnrega_db.is_file():
        print(
            f"MGNREGA database not found at {args.mgnrega_db}; "
            "skipping mart.mgnrega_heat_seasonality build (raw MGNREGA archives are excluded "
            "from handoff bundles).",
            file=sys.stderr,
        )
        return 0

    try:
        peak = _parse_months(args.peak_months)
        base = _parse_months(args.baseline_months)
        summary = build_seasonality_mart(
            args.mgnrega_db,
            peak_months=peak,
            baseline_months=base,
            n_boot=args.n_boot,
            seed=args.seed,
            output_json=args.output_json,
        )
    except LookupError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(
        f"wrote mart.mgnrega_heat_seasonality ({summary['n_districts_paired']} paired districts, "
        f"{summary['n_rows_excluded']} rows excluded, verdict={summary['verdict']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
