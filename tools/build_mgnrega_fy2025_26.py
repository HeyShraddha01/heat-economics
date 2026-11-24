"""Consolidate MGNREGA source CSVs into a district-month file and local DuckDB."""

from __future__ import annotations

import sys
from pathlib import Path

import duckdb

PERSONDAYS = "Persondays_of_Central_Liability_so_far"
OUTPUT_DATABASE = "mgnrega_fy2025_26.duckdb"
OUTPUT_CSV = "district_month_fy2025_26.csv"


def source_files(source_dir: Path) -> list[Path]:
    """Return source CSVs, excluding the manifest file."""
    return sorted(path for path in source_dir.glob("*.csv") if path.name != "MANIFEST.csv")


def build(con: duckdb.DuckDBPyConnection, files: list[Path]) -> None:
    """Create source-preserving snapshots, then derive one row per district-month."""
    con.execute(
        """
        create temp table r as
        select *,
               regexp_extract(filename, '[^/]+$') as source_file,
               row_number() over (partition by filename) as source_row
        from read_csv(
            ?, union_by_name=true, all_varchar=true, header=true, filename=true
        )
        """,
        [[str(path) for path in files]],
    )

    columns = [row[0] for row in con.execute("describe r").fetchall()]
    text_columns = {
        "fin_year",
        "month",
        "state_code",
        "state_name",
        "district_code",
        "district_name",
        "Remarks",
        "filename",
        "source_file",
        "source_row",
    }
    numeric_columns = [column for column in columns if column not in text_columns]
    numeric_select = ",\n".join(
        f'try_cast("{column}" as double) as "{column}"' for column in numeric_columns
    )
    con.execute(
        f"""
        create table raw_snapshots as
        select source_file, source_row, fin_year, month, state_code,
               trim(state_name) as state_name, district_code, district_name,
               {numeric_select}
        from r
        """
    )

    con.execute(
        f"""
        create table _ranked_snapshots as
        select *,
            case month
                when 'April' then 1 when 'May' then 2 when 'June' then 3
                when 'July' then 4 when 'Aug' then 5 when 'Sep' then 6
                when 'Oct' then 7 when 'Nov' then 8 when 'Dec' then 9
                when 'Jan' then 10 when 'Feb' then 11 when 'March' then 12
            end as month_num,
            count(*) over snapshot_window as n_snapshots,
            row_number() over (
                partition by state_code, district_code, month, fin_year
                order by "{PERSONDAYS}" desc nulls last,
                         Total_Exp desc nulls last,
                         Total_No_of_JobCards_issued desc nulls last,
                         source_file, source_row
            ) as snapshot_rank
        from raw_snapshots
        window snapshot_window as (
            partition by state_code, district_code, month, fin_year
        )
        """
    )
    con.execute("drop table raw_snapshots")
    con.execute("alter table _ranked_snapshots rename to raw_snapshots")

    con.execute(
        f"""
        create table district_month as
        with base as (
            select *,
                   min("{PERSONDAYS}") over month_window as pd_min_snapshot,
                   max("{PERSONDAYS}") over month_window as pd_max_snapshot
            from raw_snapshots
            where fin_year = '2025-2026' and snapshot_rank = 1
            window month_window as (
                partition by state_code, district_code, month
            )
        ),
        derived as (
            select base.*,
                   lag("{PERSONDAYS}") over district_window as prev_pd,
                   last_value(
                       regexp_replace(upper(trim(district_name)), '\\s+', ' ', 'g')
                   ) over latest_name_window as district_name_latest
            from base
            window
                district_window as (
                    partition by state_code, district_code order by month_num
                ),
                latest_name_window as (
                    partition by state_code, district_code order by month_num
                    rows between unbounded preceding and unbounded following
                )
        )
        select state_code, state_name, district_code, district_name,
               regexp_replace(upper(trim(district_name)), '\\s+', ' ', 'g')
                   as district_name_clean,
               district_name_latest, fin_year, month, month_num,
               make_date(
                   case when month_num <= 9 then 2025 else 2026 end,
                   case when month_num <= 9 then month_num + 3 else month_num - 9 end,
                   1
               ) as month_start,
               n_snapshots, pd_min_snapshot, pd_max_snapshot,
               coalesce("{PERSONDAYS}" - prev_pd, "{PERSONDAYS}")
                   as persondays_in_month_derived,
               (n_snapshots = 1) as flag_single_snapshot,
               (prev_pd is not null and "{PERSONDAYS}" < prev_pd)
                   as flag_fytd_decrease_vs_prev_month,
               (percentage_payments_gererated_within_15_days > 100)
                   as flag_pct_payments_invalid,
               (district_name <> regexp_replace(
                   upper(trim(district_name)), '\\s+', ' ', 'g'
               )) as flag_district_name_normalized,
               * exclude (
                   state_code, state_name, district_code, district_name,
                   district_name_latest, fin_year, month, month_num,
                   n_snapshots, pd_min_snapshot, pd_max_snapshot, prev_pd,
                   snapshot_rank, source_row
               )
        from derived
        order by state_code, district_code, month_num
        """
    )

    con.execute(
        """
        create table state_coverage as
        select state_code, state_name,
               count(distinct district_code) as districts,
               count(distinct month) as n_months,
               count(*) as n_district_months,
               'included' as status
        from district_month
        group by 1, 2
        union all select '02', 'ANDHRA PRADESH', 13, 12, 0,
            'EXCLUDED: file contains FY 2019-2020 only (156 rows), not 2025-26'
        union all select '33', 'CHHATTISGARH', NULL, NULL, 0,
            'MISSING: no file in folder'
        union all select '17', 'MADHYA PRADESH', NULL, NULL, 0,
            'MISSING: not downloaded'
        union all select '31', 'UTTAR PRADESH', NULL, NULL, 0,
            'MISSING: not downloaded'
        order by 1
        """
    )


def main() -> int:
    if len(sys.argv) != 3:
        print(
            "Usage: python tools/build_mgnrega_fy2025_26.py SOURCE_DIR OUTPUT_DIR", file=sys.stderr
        )
        return 2

    source_dir = Path(sys.argv[1]).expanduser().resolve()
    output_dir = Path(sys.argv[2]).expanduser().resolve()
    files = source_files(source_dir)
    if not files:
        print(f"No source CSV files found in {source_dir}", file=sys.stderr)
        return 2

    output_dir.mkdir(parents=True, exist_ok=True)
    database_path = output_dir / OUTPUT_DATABASE
    if database_path.exists():
        print(
            f"Refusing to replace existing database: {database_path}. "
            "Choose a new output directory to preserve prior results.",
            file=sys.stderr,
        )
        return 2

    connection = duckdb.connect(str(database_path))
    try:
        build(connection, files)
        csv_path = output_dir / OUTPUT_CSV
        escaped_path = str(csv_path).replace("'", "''")
        connection.execute(f"copy district_month to '{escaped_path}' (header, delimiter ',')")

        def query(sql: str):
            return connection.execute(sql).fetchall()

        print(
            "raw_snapshots",
            query("select count(*) from raw_snapshots")[0][0],
            "| district_month",
            query("select count(*) from district_month")[0][0],
        )
        print(
            "key unique:",
            query(
                "select count(*) = count(distinct (state_code, district_code, month)) "
                "from district_month"
            )[0][0],
        )
        print(
            "districts x months:",
            query(
                "select count(distinct (state_code, district_code)), "
                "count(distinct month) from district_month"
            )[0],
        )
        print(
            "March national PD crore:",
            query(
                f"""select round(sum("{PERSONDAYS}") / 1e7, 2)
                    from district_month where month = 'March' """
            )[0][0],
        )
        print(
            "flags:",
            query(
                "select sum(flag_single_snapshot::int), "
                "sum(flag_fytd_decrease_vs_prev_month::int), "
                "sum(flag_pct_payments_invalid::int), "
                "sum(flag_district_name_normalized::int) from district_month"
            )[0],
        )
        print(
            "excluded AP rows in raw:",
            query("select count(*) from raw_snapshots where fin_year <> '2025-2026'")[0][0],
        )
        print(
            "columns:", [row[0] for row in connection.execute("describe district_month").fetchall()]
        )
        print(f"Wrote {database_path} and {csv_path}")
    finally:
        connection.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
