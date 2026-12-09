# Electricity validation report

## CEA state-level CSV (`energy_requirement_availability_2019_2023.csv`)

### Provenance and report comparison (checked 2026-12-07)

- India Data Portal identifies the [Energy Requirement and Availability resource](https://ckandev.indiadataportal.com/dataset/power/resource/c8defaeb-6bba-4c6e-b330-4c7b5bb0a568), gives `https://cea.nic.in/api/psp_energy.php` as its extraction page, describes a monthly state-level CSV for 2019–2023, and lists an Open Data Commons Attribution License. The local extract header is `id,month,state_name,state_code,energy_requirement,energy_availability`; it has no units, table citation, or definition. On 2026-12-07 I downloaded the current public IDP datastore response (6,979 rows, 2013-01 through 2026-10) to ignored `data/raw/cea/indiadataportal_cea_power_supply_resource_2026-12-07.json`; the file digest and retrieval URL are in `data/raw/cea/source_metadata.json`. The current resource schema instead has `energy_requirement`, `energy_supplied`, and `energy_not_supplied` fields.
- The cited CEA endpoint returned HTTP 404 on 2026-12-07. The official [CEA Power Supply Position – Energy archive](https://cea.nic.in/reports/dashboardView?headingId=107&lang=en&source=archive&subHeadingId=1003&subSubHeadingId=10010&title=Power+Supply+Position+-+Energy) is available. Its monthly reports label columns `Energy Requirement` and `Energy Supplied`, state that figures are **MU net**, and say the report is compiled from data furnished by State utilities/electricity departments. A direct [February 2020 provisional report](https://www.cea.nic.in/api/dashboardReports/download-pdf/en/2c088404-7f80-4922-9c08-80c554bcc1cf#page=36) and its [corrigendum/revised report](https://www.cea.nic.in/api/dashboardReports/view-pdf/en/4ce2abb0-4210-4831-9770-d4c9e837148d#page=1) demonstrate that monthly values may later be revised. The CEA [LGBR 2023–24](https://www.cea.nic.in/api/dashboardReports/download-pdf/en/22fee1f1-d553-4ad1-bb04-c46fee4c33ff#page=26) separately describes estimated availability and an anticipated month-wise demand–supply scenario. The local series is related to monthly reported PSP values, not the LGBR forecast; `scheduled` is not the monthly report's column label.
- The exact cited endpoint was recoverable from a [Wayback capture dated 2025-03-20](https://web.archive.org/web/20250320053218id_/https://cea.nic.in/api/psp_energy.php), downloaded on 2026-12-07 to ignored `data/raw/cea/cea_psp_energy_api_wayback_2025-03-20.json` (SHA-256 `8dc48bb184e41115a5068d89181c21cac9403fb022ececdf370c1a4c5c478d2e`). Its fiscal-year arrays cover 2019-20 through 2024-25 and include `Month`, `State`, `energy_requirement`, `energy_availability`, and `fy`. For Jan 2020–Jun 2023, I matched local `energy_requirement` and `energy_availability` to this historical schema, allowing the documented DNH+Daman merger (sum the two source entities before merger), the J&K/Ladakh label variation, and rounding to 0.01 MU: **1,579/1,579 local rows have a matching pair**. One June 2022 J&K/Ladakh row matches a second conflicting archived API entry rather than the first. The captured response itself has repeated and conflicting entity-month values (including Delhi and other states); the local CSV has 67 duplicate month/state/code groups (68 excess rows). The historical capture establishes the project extract's field-level lineage much more directly than the current API comparison, but does not establish which duplicate is authoritative.
- The current IDP datastore response (downloaded the same date; 6,979 rows, 2013-01 through 2026-10) is a later, changed schema with `energy_supplied` and `energy_not_supplied`; 1,453/1,579 local rows match both current fields within 0.5 MU and 126 differ. This is supplementary only; it is not the matching historical source version.
- CEA monthly PSP reports label columns `Energy Requirement` and `Energy Supplied`, state that figures are **MU net**, and say the report is compiled from data furnished by State utilities/electricity departments. The direct [February 2020 provisional report](https://www.cea.nic.in/api/dashboardReports/download-pdf/en/2c088404-7f80-4922-9c08-80c554bcc1cf#page=36) and [corrigendum/revised report](https://www.cea.nic.in/api/dashboardReports/view-pdf/en/4ce2abb0-4210-4831-9770-d4c9e837148d#page=1) demonstrate revisions. The CEA [LGBR 2023–24](https://www.cea.nic.in/api/dashboardReports/download-pdf/en/22fee1f1-d553-4ad1-bb04-c46fee4c33ff#page=26) separately describes estimated availability and an anticipated month-wise demand–supply scenario. The matched API is therefore the monthly PSP reported series, not the LGBR anticipated forecast; it is not described as scheduled energy. Reports may be provisional/revised; avoid calling every value final actual supply.
- **Conclusion:** the source is the India Data Portal mirror of the CEA monthly State/UT `Power Supply Position (Energy)` API. The exact original table fields are `energy_requirement` and `energy_availability`; the reports establish MU net as the unit and identify the corresponding displayed supply field as `Energy Supplied`. The endpoint values are monthly utility-reported PSP, potentially provisional/revised, rather than scheduled or LGBR anticipated values. However, the API archive provides no data dictionary defining these fields or resolving duplicate/conflicting rows and vintages. Keep the project series and `_mu` metric explicitly provisional, as a system-level grid-adequacy proxy only; do not present it as a validated finding or household cooling measure.
- Sources tried: [IDP resource](https://ckandev.indiadataportal.com/dataset/power/resource/c8defaeb-6bba-4c6e-b330-4c7b5bb0a568), its [current datastore API](https://ckandev.indiadataportal.com/api/3/action/datastore_search?resource_id=c8defaeb-6bba-4c6e-b330-4c7b5bb0a568&limit=50000), the listed [CEA endpoint](https://cea.nic.in/api/psp_energy.php) (404 on 2026-12-07), the [archived endpoint capture](https://web.archive.org/web/20250320053218id_/https://cea.nic.in/api/psp_energy.php), [CEA monthly PSP archive](https://cea.nic.in/reports/dashboardView?headingId=107&lang=en&source=archive&subHeadingId=1003&subSubHeadingId=10010&title=Power+Supply+Position+-+Energy), provisional/revised reports, and the LGBR report. Remaining source request: an authoritative CEA/API data dictionary or written definition of `energy_requirement` and `energy_availability` plus an explanation of duplicate rows and revision/vintage selection. The historical API capture and current snapshot are preserved in ignored raw storage with URLs, retrieval date, and checksums in `data/raw/cea/source_metadata.json`.

- **Date range: 2020-01 → 2023-06** (1,579 rows). The filename says "2019_2023" but the
  data starts 2020-01.
- **34 distinct CEA state codes** (2..38) plus **two non-state entities**: `DVC`
  (Damodar Valley Corp., 1,931 MU) and `UTs of J&K and Ladakh` (combined). These are
  kept and flagged `entity_type = 'non_state'` in the clean model.
- Missing state codes 01 (J&K), 25, 26 (Daman & DNH) and 37 (Ladakh) are folded into the
  combined `UTs of J&K and Ladakh` row rather than reported separately.
- The name `Andaman- Nicobar` (source) does not exactly match `Andaman and Nicobar
  Islands` (LGD/PLFS), so Andaman does not join to the index — a documented coverage gap.
- `state_code` is stored as a float; NaN marks the non-state entities.

## CEA vs Grid-India reconciliation (region-level PSP)

- 20 complete region-months eligible (Jan–Apr 2025, 5 regions); **17/20 within ±2%**.
- The **3 mismatches are all Western Region** (WR Jan +2.19%, Feb +2.23%, Mar +2.60%),
  a systematic Grid "Energy Met" > CEA "Energy Supplied" definitional/transfer-accounting
  difference — not random error.
- **19 Grid-India report dates have no local file** (external acquisition still open);
  `2025-11-10` is PDF-only. May 2025 onward is incomplete (not eligible for the monthly
  test).

## Electricity availability ≠ cooling access

The local CEA portal-mirror fields are not fully authenticated and its calculated shortfall
is used only as a provisional system-level grid-adequacy proxy, not as a fully verified CEA
statistic or household cooling-access measure. The Grid-India regional "not supplied" field
is a separate regional measure. Neither establishes whether households can afford or
reliably run cooling equipment.

## State vs region shortfall — two different constructs (verified 2026-11-11)

- Region-level **actual** energy-not-supplied (`raw.cea_power_supply_monthly`,
  time_basis='month'): NR 0.97%, ER 1.07%, NER 0.85%, WR 0.04%, SR 0.04% — tiny and
  near-uniform.
- State-level CEA CSV shortfall (requirement − availability): 0–25% (much larger).
- **Spearman correlation between the two = 0.142 (n=32)** — essentially uncorrelated
  in the extracted series. The state-mirror CSV's actual/anticipated basis is unverified,
  while the region PSP is actual energy-not-supplied; therefore this is not a confirmed
  comparison between anticipated and actual measures. The coefficients alone do not
  establish household adaptive capacity. Treat state electricity only as a provisional
  system-level proxy; direct cooling-access evidence is needed for household claims.

## Status

Electricity inputs are extracted and reconciled; the state CSV is an unverified mirror
(`provenance_status: unverified_mirror`) and is used only as a provisional proxy. No
interpolation or imputation; missing states/dates are documented, not filled.
