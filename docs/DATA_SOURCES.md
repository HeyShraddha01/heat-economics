# Data sources

Canonical raw-source inventory and integration state. This document mirrors
[`research/source_inventory.md`](research/source_inventory.md) and
[`data_manifest.json`](data_manifest.json); the source inventory remains the authoritative record.
`data/` is Git-ignored — **no raw file is committed or redistributed**.

## Sources used

| Source | Location / origin | Period & geography | Licence / terms | Status in repo |
|---|---|---|---|---|
| **PLFS 2025** person/household CSV + layout + Appendix B | `data/raw/plfs/` (MoSPI NADA catalog) | Calendar 2025, national | **Restricted — no redistribution**; weight `MULT/100` | Loaded locally; layout validated; never committed |
| **NASA POWER** daily climate | `data/raw/nasa_power/` (935 JSON) | 2010-01 → 2026-03, 3,651 cells | Open API, reproducible | Local only |
| **WorldPop India 2020** | `data/raw/worldpop/ind_ppp_2020_constrained.tif` (~506 MB) | 2020 | CC BY 4.0 | Local only; area-weighted population |
| **geoBoundaries IND ADM2 2021** | `data/raw/geoboundaries/IND_ADM2_2021/` | 2021 districts | **ODbL 1.0** (share-alike) | Derived geometry committed; notice at `web/public/data/BOUNDARIES_NOTICE.md` |
| **LGD districts** | `data/raw/lgd/.../lgd_districts.csv` (785 rows) | accessed 2026-11-08 | Open Govt Data (India) | Local only; district↔state resolution |
| **MGNREGA FY 2025-26** | `data/raw/mgnrega/` (data.gov.in) | FY 2025-26, **partial** (30 states / 555 districts) | Open Govt Data | Local only; descriptive, outside the index |
| **CEA PSP monthly reports** | `data/raw/cea/*.pdf` (162 PDFs) | Apr 2019 – Dec 2025, regions | Public CEA reports | Local only |
| **CEA state energy CSV** | `data/raw/cea/energy_requirement_availability_2019_2023.csv` (1,579 rows) | 2020-01 → 2023-06, state | ODC-BY (India Data Portal mirror); **provenance/units unconfirmed** | Local only; provisional adaptive-capacity proxy |
| **Grid-India daily PSP** | `data/raw/grid_india/` (345 XLS + 3 PDF) | calendar 2025 | Public Grid-India reports | Local only; 19 dates missing |
| **TUS 2024 published tables** | `dbt/seeds/tus_2024_published.csv` (666 rows) | 2024, age 6+ | Public MoSPI tables; **unit microdata gated** | Seed committed; context only |
| **Survey of India Political Map 13th Ed/2026** | `data/raw/survey_of_india/` | 1:4M | Visual reference only | Not redistributed; overlay open |

**Validation-only (not index inputs):** PLFS Annual Report 2025 benchmarks
(`dbt/seeds/benchmarks_official.csv`), MoSPI Appendix B Table (1RSE) workbook (downloaded 2026-12-07).

## Data-schema contracts

`docs/contracts/*.yaml` encode six source schemas: CEA PSP, CEA state, Grid-India, PLFS 2025 CSV,
NASA POWER cell, and TUS.

## Key limitations and provenance caveats

- **PLFS microdata** is restricted and must never be committed or redistributed.
- **CEA state CSV** provenance, units, and actual-vs-anticipated basis are **unconfirmed**; it is used
  only as an explicitly provisional grid-adequacy proxy (decisions D4, D10).
- **Grid-India** has 19 missing report dates; Western-region figures are systematically +2.2–2.6% vs
  CEA.
- **MGNREGA FY 2025-26** is partial coverage (Andhra Pradesh, Chhattisgarh, Madhya Pradesh, Uttar
  Pradesh not consolidated) with undated cumulative snapshots.
- **Warm nights** use a fixed `Tmin ≥ 25 °C` threshold, not a climatological baseline.
- **Heat index** pairs `Tmax` with daily-mean relative humidity (upper bound).

## Not integrated / blocked

- **IMD gridded** — no source files; needed for the 1991–2020 warm-night baseline.
- **Official PLFS Appendix B RSE comparison** — workbook downloaded; state-level comparison pending.
- **TUS unit-level** — microdata gated; only published table seeds are used.
- **Snowflake** — no account; parity not run (deferred).
- **NWIC state boundaries** — reuse terms unconfirmed; excluded from Git.
