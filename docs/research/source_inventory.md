# Source inventory

Canonical, current inventory of raw source files and their integration state. This
document supersedes `chatgpt_handoff/project_audit/DATA_INVENTORY.md` (a Nov-7 snapshot).
`data/` is Git-ignored. No original raw file is moved, renamed, edited or deleted.

## Raw sources

| Source | Location | Period / geography | Processing state | Canonical output |
|---|---|---|---|---|
| PLFS 2025 person/household CSV + layout + references + Appendix B 1RSE workbook | `data/raw/plfs/` (11 files; public workbook downloaded 2026-12-07) | Calendar 2025, national | Layout/row-count/key/weight validated; `MULT/100` and female LFPR 15+ reproduced (40.0/45.9/27.7). Official Table (1RSE) workbook now local; project comparison still needs an aggregate RSE export. | `raw.plfs_person_2025_csv`; `tools/load_plfs_2025_csv.py` |
| NASA POWER daily climate | `data/raw/nasa_power/` (935 JSON) | Daily 2010-01..2026-03 | Validated; 21.67M cell-days, 3,651 cells | `raw.power_daily_cell` |
| WorldPop India 2020 | `data/raw/worldpop/ind_ppp_2020_constrained.tif` (~506 MB) | 2020, EPSG:4326 | Raster is population **counts**; area-weighted state total 1.408B | `geo.cell_state_weight`, `geo.state_population` |
| geoBoundaries ADM2 2021 | `data/raw/geoboundaries/IND_ADM2_2021/` | Districts (735 source features; 1 unlabeled polygon) | District map asset; state outline dissolve retains the unlabeled Ladakh polygon | `geo/crosswalk.py`, `geo/population_weights.py`, `tools/build_district_map_assets.py` |
| Survey of India Political Map, English, 13th Edition/2026 | `data/raw/survey_of_india/Survey_of_India_Political_Map_English_1_4M_13th_Edition_2026.pdf` | India, 1:4,000,000 | Public PDF downloaded 2026-12-07 and visually inspected; georeferenced overlay remains open | Visual reference only; no geometry extracted or redistributed |
| LGD districts | `data/raw/lgd/ogd_districts_accessed_2026-11-08/lgd_districts.csv` | 785 rows, 36 states | District→state name resolution (+60-entry override) | `geo/population_weights.py` |
| MGNREGA FY 2025-26 | `data/raw/mgnrega/` | 30 states, 555 districts, partial | Supplied CSV + DuckDB parity validated | `raw.mgnrega_district_month` → clean/mart |
| CEA PSP monthly (PDF) | `data/raw/cea/*.pdf` (162 PDFs) | Monthly Energy/Peak, Apr 2019–Dec 2025, regions | Extracted 13,142 records; Apr-2021 Peak is `wrong_report_type` | `raw.cea_power_supply_monthly` |
| **CEA state energy CSV** | `data/raw/cea/energy_requirement_availability_2019_2023.csv` (1,579 rows); archived API capture and current IDP snapshot downloaded 2026-12-07 | Monthly 2020-01..2023-06, **state level** | All 1,579 local field pairs match the 2025-03-20 archived API capture to 0.01 MU after entity merger/name reconciliation. CEA reports establish MU net / Energy Supplied; duplicate conflicts and revision selection remain unresolved. Keep indicator provisional. | `raw.cea_energy_requirement_availability` → `clean.clean_cea_energy_requirement_availability` |
| Grid-India reports | `data/raw/grid_india/` (345 XLS + 3 PDF) | Daily 2025 | 25,875 XLS + 225 PDF rows; 19 dates missing | `raw.grid_india_psp_daily` |
| TUS 2024 published tables | `data/raw/time_use_survey/` (10 files + manifests) | Published state/all-India, age 6+ | Statements 6.1/7.1 extracted; 666 rows | `dbt/seeds/tus_2024_published.csv` |

## Derived outputs (in `data/power_analytics.duckdb` and `data/heat.duckdb`)

| Table | Derived from | Notes |
|---|---|---|
| `geo.cell_state_weight` | WorldPop × geoBoundaries × LGD | **Area-weighted** (cell box ∩ state), 1,509 rows, 36 states |
| `geo.state_population` | same | totals 1.408B |
| `geo.cell_district_weight`, `geo.district_population` | centroid point-in-polygon | **Deprecated** (rejected method); retained for comparison only |
| `mart.weather_state_daily`, `mart.heat_state_year` | `raw.power_daily_cell` × area-weighted state | heat day = HI≥41 °C; warm night = Tmin≥25 °C sensitivity |
| `clean.clean_cea_energy_requirement_availability` | CEA state CSV | state_code_2d, entity_type, shortfall |

## Not integrated / blocked

- **IMD gridded** — no source files; needed for the 1991–2020 warm-night baseline and POWER cross-check.
- **Official PLFS Appendix B RSE comparison** — the official [Table (1RSE) workbook](https://www.mospi.gov.in/uploads/documents/publicationsReports/APPENDIX-B/Table%20(1RSE).xlsx) was downloaded on 2026-12-07 to ignored raw storage as `data/raw/plfs/PLFS_2025_Appendix_B_Table_1RSE.xlsx` (SHA-256 `04f07278702dbc77826b62ae39ebe4ad6b1942d0587a8e13f6fe4bd437226653`). It contains age 15+ usual-status female LFPR RSEs by rural, urban and rural+urban geography; the official all-India values are 0.45%, 0.68%, and 0.38%. To compare state estimates without touching restricted unit records, export the corresponding aggregate rows from `mart_plfs_estimates_2025` (`geo_level=state`, `indicator=lfpr`, `basis=ps_ss`, female, sectors rural/urban/total) to a CSV.
- **19 Grid-India dates** — missing reports, external acquisition.
- **Snowflake** — no account; parity not run.
