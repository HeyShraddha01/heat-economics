# MGNREGA District-wise Data, FY 2025-26: Guide

> Project copy of the supplied dataset guide. Source: data.gov.in, “District-wise MGNREGA Data at a Glance.” The supplied source-state CSV inputs are not included here. The DuckDB `raw_snapshots` table is a retained snapshot record, not a substitute for the original source files; independent end-to-end reproduction cannot be claimed. No source download date is asserted.

## Project use and interpretation

MGNREGA is an intended source for describing women's participation in rural public employment. Potential measures include monthly total persondays, women's persondays, women's share of programme persondays and household participation. Employment intensity requires verified definitions and denominators. These are programme participation measures, not total women's employment; PLFS remains the source for broader labour-market estimates, and their denominators must not be combined. MGNREGA does not directly measure workplace heat exposure. Do not assume all programme work is outdoor or equally heat-exposed. Initial climate comparisons should be descriptive, not causal. Current decision D6 keeps MGNREGA outside the composite index.

NASA POWER daily data covers the complete April 2025–March 2026 FY date window. These gridded observations have not been joined to MGNREGA districts or analytically integrated.

The project’s descriptive mart uses `persondays_in_month_derived` for monthly total persondays and derives monthly women’s persondays by differencing consecutive cumulative `Women_Persondays` within `state_code + district_code` (April equals April FYTD). It retains negative differences and flags; a zero monthly total leaves the share undefined. Every output row carries the partial-coverage caveat. This programme-participation mart is separate from PLFS and climate models and is not included in the composite index.

## 1. What this dataset is
District-by-month MGNREGA figures for FY 2025-26 (April 2025 to March 2026), consolidated from the per-state CSVs downloaded from data.gov.in ("District-wise MGNREGA Data at a Glance").

**It is NOT nationwide.** It covers 30 states/UTs and 555 districts.

| Status | States |
|---|---|
| Included | Andaman & Nicobar, Arunachal Pradesh, Assam, Bihar, DN Haveli & DD, Goa, Gujarat, Haryana, Himachal Pradesh, Jammu & Kashmir, Jharkhand, Karnataka, Kerala, Ladakh, Lakshadweep, Maharashtra, Manipur, Meghalaya, Mizoram, Nagaland, Odisha, Puducherry, Punjab, Rajasthan, Sikkim, Tamil Nadu, Telangana, Tripura, Uttarakhand, West Bengal |
| Excluded | Andhra Pradesh: its file contains FY 2019-20 only, not 2025-26 |
| Missing | Chhattisgarh (no file), Madhya Pradesh, Uttar Pradesh (not downloaded) |

Coverage check: these states total about 89.7 crore persondays for April-September 2025, against 132.5 crore nationally (LibTech report). Roughly a third of the national total is absent.

## 2. What was wrong with the raw files, and why they needed work
- **Many rows per district-month.** Each district-month has 1 to 31 rows (median 20). They are not exact duplicates (0 found) but different as-of snapshots, and the files have no date column.
- **Values are year-to-date.** Persondays rise across snapshots and across months, so each month's figure is cumulative from April, not that month alone.
- **File order is not time order.** 97% of district-months decrease somewhere in file order, so "keep the last row" gives wrong answers.
- **Andhra Pradesh was the wrong year.**
- **One column is unusable.** `percentage_payments_gererated_within_15_days` is above 100 in 4,801 kept rows (max about 13,900).
- **Inconsistent district names.** 778 rows differ in case or spacing, and 8 districts were renamed during the year (for example Gaya became Gayaji, Ahmednagar became Ahilyanagar, Ramanagara became Bengaluru South, plus six in West Bengal), so the same code carries two names. Filtering by name can silently drop months.

## 3. What we did
- Loaded all 31 state files (127,217 rows) and confirmed they share one 36-column layout.
- Checked for missing values, junk text and exact duplicates (none found).
- Worked out that repeats are snapshots of year-to-date totals, with no date to order them.
- Dropped Andhra Pradesh's 156 rows as FY 2019-20.
- For each district-month, kept the one snapshot with the highest persondays, with ties broken by total expenditure, then job cards issued. Whole rows are kept, never mixed across snapshots.
- Added a clean district name, a stable latest district name per code, a month start date, a derived monthly persondays column, and four quality flags. No values were edited or imputed.
- Verified the result: 555 districts x 12 months = 6,660 rows, no missing district-months, unique keys.
- Cross-checked against a published national figure (see the coverage check above).

## 4. Files
| File | What it is |
|---|---|
| `mgnrega_fy2025_26.duckdb` | The database (open this first) |
| `district_month_fy2025_26.csv` | The main table as a flat file (6,660 rows) |
| `README_data_notes.md` | Short technical notes |
| `build_consolidated.py` | Rebuilds everything from the state CSVs |

**Tables in the database**
- `district_month`: the clean table, one row per district per month.
- `raw_snapshots`: every original row, with `n_snapshots` and `snapshot_rank` (rank 1 is the row kept).
- `state_coverage`: included, excluded and missing states.

## 5. How to use it

**Open it** (Python, `pip install duckdb`; or the DuckDB CLI):
```python
import duckdb

con = duckdb.connect("mgnrega_fy2025_26.duckdb", read_only=True)
con.sql("select * from district_month limit 5").show()
```

**Key and columns**
- Join and group on `state_code` + `district_code`. Never use district names as a key. Every code has all 12 months, but names can change mid-year.
- For a readable label use `district_name_latest` (the most recent spelling for that code). `district_name_clean` is the as-reported name for that month and can differ between months.
- Codes are NREGA codes, not LGD codes. A crosswalk to LGD would need to be built separately.
- Month order is in `month_num` (1 = April ... 12 = March) and `month_start` (a date).
- Original columns keep their source names.

**Full-year total per district** (March is the cumulative figure for the whole year):
```sql
select state_name, district_name_latest,
       Persondays_of_Central_Liability_so_far as persondays_fy,
       Total_Exp as total_exp_lakh
from district_month
where month = 'March'
order by persondays_fy desc;
```

**State totals for the year:**
```sql
select state_name, count(*) districts,
       sum(Persondays_of_Central_Liability_so_far) as persondays_fy
from district_month
where month = 'March'
group by 1 order by 3 desc;
```

**Month-by-month trend for one district** (cumulative and in-month):
```sql
select month_start, Persondays_of_Central_Liability_so_far as persondays_cumulative,
       persondays_in_month_derived
from district_month
where state_code = '05' and district_code = '0507'   -- Gaya / Gayaji, Bihar
order by month_num;
```

**Women's share of persondays by state:**
```sql
select state_name,
       round(100.0 * sum(Women_Persondays) / nullif(sum(Persondays_of_Central_Liability_so_far), 0), 1) as women_pct
from district_month
where month = 'March'
group by 1 order by 2 desc;
```

**Export to CSV or pandas:**
```python
df = con.sql("select * from district_month").df()
```

## 6. Rules of thumb
- **Use March for full-year totals.** Do not add up the 12 months, because each month is already cumulative.
- **Filter by code, not by name.** A name filter such as `district_name_clean = 'GAYA'` returns 9 of 12 months because it was renamed Gayaji.
- **Handle the flags.** Filter or review these rows before drawing conclusions:
  - `flag_fytd_decrease_vs_prev_month` (12 rows): year-to-date persondays fell versus the previous month. `persondays_in_month_derived` is negative there.
  - `flag_single_snapshot` (31 rows): only one snapshot existed, so the value is less reliable.
  - `flag_pct_payments_invalid` (4,801 rows): do not use that percentage column.
  - `flag_district_name_normalized` (778 rows): spelling differed from the clean name.
- **Use the check columns.** `n_snapshots`, `pd_min_snapshot` and `pd_max_snapshot` show how many snapshots a district-month had and how far apart they were.
- **Expenditure columns are in lakh rupees** (for example `Total_Exp`). Persondays are absolute counts.
- **Do not describe this as nationwide.** Say "30 states and UTs, FY 2025-26; AP, CG, MP and UP not covered."

## 7. Limitations
- "Latest" means the highest observed snapshot, not a verified month-end. Snapshot dates are unknown.
- Rule choice matters at district level. At the national level, March persondays are 154.35 crore with this rule versus 150.75 crore using "last row in file".
- West Bengal shows 0 persondays all year but non-zero expenditure. A published report (LibTech) also records no persondays for West Bengal in either year, so this looks genuine. Lakshadweep is all zeros.
- The derived average wage is unreliable in early-month snapshots.
- If you add the missing states later, check their snapshot pattern before applying the same rule, then rerun `build_consolidated.py`.
