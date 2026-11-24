# District-wise MGNREGA data, FY 2025-26 (consolidated)

> Project copy of the supplied technical notes. The original state-wise source CSVs are absent; `raw_snapshots` does not replace them, so independent end-to-end reproduction cannot be claimed. No download date is asserted.

## Source
- Per-state CSVs downloaded from data.gov.in, "District-wise MGNREGA Data at a Glance" (31 files, 127,217 rows).
- Original columns are kept, with the original names (including the source typo `percentage_payments_gererated_within_15_days`).

## Structure
- `raw_snapshots`: every input row, typed, with `source_file`, `source_row`, `n_snapshots`, `snapshot_rank` (1 = row kept).
- `district_month`: one row per state_code + district_code + month (6,660 rows = 555 districts x 12 months), FY 2025-26 only.
- `state_coverage`: which states are included, excluded or missing.
- `district_month_fy2025_26.csv`: same as `district_month`, for tools that need a flat file.

## What the repeated rows are
- The source has no date column. Each district-month has 1-31 rows (median 20) that are different as-of snapshots, not exact duplicates (0 exact duplicates).
- Cumulative figures (persondays, women persondays, households worked) rise across snapshots within a month and across months, so values are FY-to-date, not monthly.
- File order is NOT time order (97% of groups decrease somewhere in file order), so "keep last row" is invalid.

## Cleaning rules
1. Keep FY 2025-2026 rows only. Andhra Pradesh's file (156 rows) is entirely FY 2019-2020 and is excluded (kept in `raw_snapshots`).
2. Per district-month, keep ONE whole row, never mixing columns from different rows: highest `Persondays_of_Central_Liability_so_far`, ties by highest `Total_Exp`, then `Total_No_of_JobCards_issued`, then file/row.
3. `district_name_clean` = upper-cased, trimmed, whitespace-collapsed. Use `state_code` + `district_code` as the key, not names (8 districts were renamed mid-year, e.g. Gaya to Gayaji); `district_name_latest` gives one stable name per code. Codes are NREGA codes, not LGD codes.
4. `persondays_in_month_derived` = FYTD persondays minus previous month's (April = FYTD). Negative where FYTD decreases (see flags).
5. The project’s monthly women-persondays measure is derived as `Women_Persondays` minus the prior month’s cumulative value within `state_code + district_code` (April = April FYTD). Negative differences are preserved. Monthly women’s share uses derived women persondays divided by `persondays_in_month_derived`; a zero monthly total yields an undefined share.
6. Nothing is imputed or edited.

## Flags
- `flag_single_snapshot` (31 rows): only one snapshot existed (mostly West Bengal, Telangana, Lakshadweep).
- `flag_fytd_decrease_vs_prev_month` (12 rows): kept FYTD persondays lower than the previous month's.
- `flag_pct_payments_invalid` (4,801 rows): `percentage_payments_gererated_within_15_days` > 100 (max about 13,900). Do not use this column without checking.
- `flag_district_name_normalized` (778 rows): name differed in case/spacing from the clean form.

## Limitations
- Partial coverage only: FY 2025-26, 30 states/UTs and 555 districts; not nationwide. Andhra Pradesh excluded (available file was FY 2019-20), Chhattisgarh unavailable, Madhya Pradesh and Uttar Pradesh not downloaded.
- NOT nationwide. Missing: Chhattisgarh (no file), Madhya Pradesh, Uttar Pradesh (not downloaded), Andhra Pradesh (wrong year). Cross-check: LibTech reports 132.5 crore persondays nationally for Apr-Sep 2025 versus about 89.7 crore here at September.
- "Latest" is the highest observed snapshot, not a verified month-end. Snapshot dates are unknown, so a month's kept row may be from mid-month.
- West Bengal shows 0 persondays all year (LibTech also reports none) but non-zero expenditure. Lakshadweep is all zeros.
- Average wage is derived and unreliable in early-month snapshots.
- Rule sensitivity: national March persondays are 154.35 crore with this rule versus 150.75 crore using "last row in file".
