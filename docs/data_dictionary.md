# Data dictionary

Generated from `docs/contracts/*.yaml` and `dbt/models/schema.yml`.
Layer: RAW (as received) -> CLEAN (typed/coded) -> MART (estimates).

## raw.cea_power_supply_monthly
_Layer: raw_

Source-faithful extraction of monthly CEA Power Supply Position PDFs. Values are net source values; month and FYTD bases remain separate. State/entity labels are not joined to other geography systems.

| column | type | description |
|---|---|---|
| `report_type` | string allowed=['energy', 'peak'] |  |
| `period_month` | date (first_day_of_month) |  |
| `time_basis` | string allowed=['month', 'fytd'] |  |
| `source_geography_label` | string not null |  |
| `source_region_label` | string |  |
| `source_region_code` | string allowed=['NR', 'WR', 'SR', 'ER', 'NER'] |  |
| `geography_scope` | string allowed=['source_entity', 'region', 'all_india'] |  |
| `energy_requirement_mu_net` | float64 (MU) |  |
| `energy_supplied_mu_net` | float64 (MU) |  |
| `energy_not_supplied_mu_net` | float64 (MU) |  |
| `energy_not_supplied_pct` | float64 (percent) |  |
| `peak_demand_mw_net` | float64 (MW) |  |
| `peak_met_mw_net` | float64 (MW) |  |
| `demand_not_met_mw_net` | float64 (MW) |  |
| `demand_not_met_pct` | float64 (percent) |  |
| `source_header_json` | string not null |  |
| `source_values_json` | string not null |  |
| `source_file` | string not null |  |
| `source_sha256` | string not null |  |
| `source_page` | integer not null |  |
| `source_table` | integer not null |  |
| `source_group` | integer not null |  |
| `extraction_method` | string not null |  |

## raw.grid_india_psp_daily
_Layer: raw_

Daily Grid-India MOP_E extraction from acquired XLS workbooks and readable PDF samples. Report observation date and date of reporting are separate. Source entity labels are retained and no district or state crosswalk is applied.

| column | type | description |
|---|---|---|
| `obs_date` | date (observation_date) |  |
| `date_of_reporting` | date (report_date) |  |
| `region_source_label` | string |  |
| `entity_source_label` | string not null |  |
| `geography_scope` | string allowed=['region', 'national', 'source_entity'] |  |
| `evening_peak_demand_met_mw` | float64 (MW) |  |
| `peak_shortage_mw` | float64 (MW) |  |
| `energy_met_mu` | float64 (MU) |  |
| `energy_shortage_mu` | float64 (MU) |  |
| `max_demand_met_day_mw` | float64 (MW) |  |
| `time_of_max_demand_met` | string |  |
| `state_shortage_during_max_demand_mw` | float64 (MW) |  |
| `state_drawal_schedule_mu` | float64 (MU) |  |
| `state_od_ud_mu` | float64 (MU) |  |
| `state_max_od_mw` | float64 (MW) |  |
| `source_headers_json` | string not null |  |
| `source_values_json` | string not null |  |
| `source_file` | string not null |  |
| `source_format` | string allowed=['XLS', 'PDF'] |  |
| `source_sha256` | string not null |  |
| `source_sheet` | string not null |  |
| `source_row` | integer not null |  |
| `source_page` | integer |  |
| `reported_for_previous_day` | boolean not null |  |
| `reporting_date_evidence` | string not null |  |
| `extraction_method` | string not null |  |
| `source_observation_date_text` | string not null |  |

## raw.plfs_person_2025_csv
_Layer: raw_

Official PLFS 2025 Schedule 10.4 person CSV, preserving source headers and values.

| column | type | description |
|---|---|---|
| `required` | ['qtr', 'month', 'visit', 'sec', 'st', 'dc', 'nss_reg', 'bstrm', 'strm', 'grp', 'sstrm', 'sro', 'mfsu', 'sss', 'ssu', 'srl', 'nsc', 'zst', 'caph', 'smallh', 'sex', 'age', 'pas', 'sas', 'acws', 'ind_pas', 'ind_sas', 'loc_pas', 'loc_sas', 'mult'] |  |
| `non_nullable` | ['qtr', 'month', 'visit', 'sec', 'st', 'dc', 'nss_reg', 'bstrm', 'strm', 'grp', 'sstrm', 'sro', 'mfsu', 'sss', 'ssu', 'srl', 'nsc', 'zst', 'caph', 'smallh', 'sex', 'age', 'pas', 'acws', 'mult'] |  |
| `nullable_activity` | ['sas', 'ind_pas', 'ind_sas', 'loc_pas', 'loc_sas'] |  |
| `default_nullability` | nullable |  |
| `blank_policy` | preserve_empty_as_empty_string |  |
| `default_storage_type` | string |  |
| `semantic_fields` | ? |  |
| `allowed_values` | ? |  |

## raw.power_daily_cell
_Layer: raw_

NASA POWER daily observations by grid cell. Values are retained as received; the raw missing-value sentinel is not converted during loading. Parameter-specific tile responses are consolidated to this wide cell-day schema after overlap equality checks.

| column | type | description |
|---|---|---|
| `cell_id` | string | Grid-cell identifier. |
| `obs_date` | date (calendar_date) | Observation date. |
| `lat` | float64 (degrees_north) | Grid-cell latitude. |
| `lon` | float64 (degrees_east) | Grid-cell longitude. |
| `source_tile_ids` | string not null | Sorted, pipe-delimited NASA POWER tile directory IDs that supplied the cell-day row. Identical overlaps are collapsed without averaging; source tile provenance is retained. |
| `t2m_max` | float64 (degrees_celsius) | Daily maximum air temperature at 2 metres. |
| `t2m_min` | float64 (degrees_celsius) | Daily minimum air temperature at 2 metres. |
| `rh2m` | float64 (percent) | Relative humidity at 2 metres. |
| `t2mwet` | float64 (degrees_celsius) | Wet-bulb temperature at 2 metres. |
| `t2mdew` | float64 (degrees_celsius) | Dew-point temperature at 2 metres. |

## tus_2024_published
_Layer: seed_

Published TUS 2024 State/UT Statements 6.1 and 7.1, age six years and above. The per-participant and per-person definitions are stored independently. This is not unit-level microdata and contains no district estimates.

| column | type | description |
|---|---|---|
| `reference_year` | integer allowed=[2024] |  |
| `age_base` | string allowed=['6 years and above'] |  |
| `measure_basis` | string allowed=['per_participant', 'per_person'] |  |
| `state_source_label` | string not null |  |
| `activity_source_label` | string not null |  |
| `unit` | string allowed=['minutes per day'] |  |
| `rural_male` | float64 (minutes_per_day) |  |
| `rural_female` | float64 (minutes_per_day) |  |
| `rural_person` | float64 (minutes_per_day) |  |
| `urban_male` | float64 (minutes_per_day) |  |
| `urban_female` | float64 (minutes_per_day) |  |
| `urban_person` | float64 (minutes_per_day) |  |
| `rural_urban_male` | float64 (minutes_per_day) |  |
| `rural_urban_female` | float64 (minutes_per_day) |  |
| `rural_urban_person` | float64 (minutes_per_day) |  |
| `source_file` | string not null |  |
| `source_sha256` | string not null |  |
| `source_page` | integer not null |  |
| `source_table` | string allowed=['Statement 6.1', 'Statement 7.1'] |  |
| `source_table_row` | integer not null |  |
| `source_header_json` | string not null |  |
| `source_values_json` | string not null |  |
| `extraction_method` | string not null |  |

## dbt models (CLEAN / MART)

| model | description |
|---|---|
| `clean_plfs_person` |  |
| `clean_weather_cell_daily` |  |
| `mart_plfs_estimates` |  |
| `clean_mgnrega_district_month` | Typed MGNREGA district-month values with cumulative and derived monthly measures. |
| `mart_mgnrega_women_share_month` | Descriptive women’s share of MGNREGA programme persondays by district and month. Partial coverage is explicitly attached to every row; this mart is not an index input. |
| `clean_plfs_person_2025` | Official PLFS 2025 person CSV classified and typed, with the design keys (var_stratum, psu, nsc) required for the official SRSWR variance. |
| `mart_plfs_estimates_2025` | Official-design survey-weighted ratio estimates at district / NSS-region / state / national level, with the SRSWR variance (NSC finite-population correction). |
