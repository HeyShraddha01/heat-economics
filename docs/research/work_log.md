# Work log

Chronological record of implementation sessions. Each entry: what changed, what was
tested, what remains. This is the live log; the Nov-7 `chatgpt_handoff/project_audit/`
reports are a stale snapshot superseded by `docs/research/` and this log.

## 2026-12-23 — local pipeline refresh and safe validation

**Changed and refreshed**
- Added the missing `openpyxl` ingestion dependency and updated the grid snapshot-loader test fixture to match the current mart columns.
- Changed manifest generation to mark restricted PLFS unit data as excluded without checking, sizing, or hashing its path. Regenerated the manifest after the aggregate snapshot refresh; the PLFS entry contains no size, checksum, or row counts.
- Refreshed the aggregate snapshot from existing aggregates plus rebuilt grid and MGNREGA marts. The raw-rebuild path was not used because it can process PLFS microdata.
- Updated the README with the observed live Netlify URL and corrected the brief, thesis, and backlog RSE wording.
- Replaced the generated brief with the user's final visual brief PDF at `docs/brief/Where_Heat_Meets_Womens_Work_Policy_Brief.pdf` and removed the superseded Markdown, HTML, and PDF versions. PDF metadata confirms two A4 pages; both pages were visually checked for clipping.

**Verified locally**
- `make grid-build`: passed; 33 geography models.
- `make mgnrega-seasonality`: passed; 524 paired districts, 417 excluded rows, verdict `lower_in_peak`.
- `make snapshot-refresh`: passed; 33 states, 17 claims.
- `make manifest` and `make check-claims`: passed; explicit manifest privacy assertions passed.
- `make test-slow`: 128 passed, 4 skipped. Opt-in PLFS microdata validation remained disabled.
- `make lint`: passed. `make transpile-check`: 56 compiled models, 0 issues.
- Frontend snapshot contract and build passed. ESLint exited successfully with 1,135 warnings and 0 errors, mainly from the generated MapLibre worker.
- State-level PLFS aggregate mart inspection found only state codes `01` and `02`; this is insufficient for the requested statewide RSE comparison. No unit-level PLFS file was opened.

## 2026-12-07 — public source checks and local verification limits

**Sources and evidence**
- Followed the India Data Portal CEA energy resource to its listed endpoint (`https://cea.nic.in/api/psp_energy.php`, HTTP 404), downloaded its current datastore snapshot, and recovered the original endpoint schema from a Wayback capture dated 2025-03-20. The archived source response is saved in ignored raw storage with URL, capture/retrieval dates, and SHA-256 recorded in `data/raw/cea/source_metadata.json`. All 1,579 local state-month requirement/availability pairs match the historical capture to 0.01 MU after DNH+Daman merger and J&K/Ladakh label reconciliation. The archived response contains repeated/conflicting state-month rows, and the local CSV has 67 duplicate month/state/code groups (68 excess rows); June 2022 J&K has a match among conflicting source entries. CEA PSP reports label the measures Energy Requirement/Energy Supplied and state MU net; report revisions mean vintage/duplicate choice and a formal API field definition remain unresolved. The series and proxy remain provisional.
- Downloaded the public MoSPI PLFS 2025 Appendix B Table (1RSE) workbook from `https://www.mospi.gov.in/uploads/documents/publicationsReports/APPENDIX-B/Table%20(1RSE).xlsx` into ignored `data/raw/plfs/`. It identifies usual status (ps+ss), State/UT, age 15+ and has female LFPR RSEs of 0.45% rural, 0.68% urban and 0.38% rural+urban for all India. State-by-state comparison remains pending an aggregate export from `mart_plfs_estimates_2025`; no restricted unit records were read.
- Downloaded and visually inspected Survey of India’s English Political Map, 13th Edition/2026, 1:4,000,000, from `https://surveyofindia.gov.in/UserFiles/files/POL_MAP_4M_ENGLISH_13thEdn2026%281%29.pdf`. A georeferenced overlay against the geoBoundaries GeoJSON was not completed; see `geographic_coverage_report.md`. NWIC geometry remains excluded; geoBoundaries ADM2 2021 and ODbL attribution remain in use.

**Local checks**
- No project `.venv`, DuckDB-capable Python environment, dbt CLI, or frontend `node_modules` is present; dependencies were not installed. `make build` stopped because `.venv/bin/python` is missing. Standard and slow `pytest` invocations both stopped during collection with `ModuleNotFoundError: duckdb`; no tests ran. `make transpile-check` stopped because `.venv/bin/dbt` is missing; direct `tools.transpile_check` stopped because `sqlglot` is missing. Frontend lint stopped because `eslint` is missing, and frontend build stopped in its prebuild hook because `maplibre-gl` is missing.
- Claims/copy gate passed. `npm run test --prefix web` passed the snapshot contract (33 states, 17 claims, 326 districts). Did not run the manifest generator: its raw-input specs hash the restricted PLFS person CSV, which would access unit-level microdata. A static privacy check found zero staged paths, zero tracked PLFS raw/database paths, `plfs_2025` marked `excluded_from_archive` in the manifest, and no tracked database artifact. No restricted PLFS unit file was opened or inspected.
- Rendered the brief through installed headless Chromium to `/tmp` with external font requests blocked; confirmed exactly two A4 pages and visually inspected both with no clipping. `[Author Name]` and `[Live dashboard URL]` placeholders remain.

## 2026-11-24 — local handoff cleanup and current-strategy alignment

**Changed**
- Added `docs/README.md` as the documentation index and updated the recommendations with current decisions. The mentor-provided root README and Instructions were restored and left unchanged.
- Updated the implementation matrix, remaining-work list, and thesis-method outline; the current docs now distinguish settled user choices from open evidence checks.
- Corrected the index module description and made the real snapshot builder omit composite scores and ranks. The demo snapshot helper now writes to a separate illustrative filename.
- Added frontend build/lint/dev Make targets and ignored generated frontend artifacts/logs. The aggregate snapshot is eligible for review as a public asset; the NWIC-derived map is now explicitly ignored until its reuse terms are confirmed.
- Shortened dashboard labels, replaced the unavailable national-composite card with the verified all-India PLFS 2025 LFPR benchmark, and made absent component values render as unavailable rather than zero. The final pre-commit pass also removed review-status UI and the nonfunctional climate-year selector.
- Reformatted Python utility scripts, made the MGNREGA consolidation tool refuse to overwrite an existing output database, and updated its generated robustness wording to match the current decisions.

**Verified locally**
- `make build HEAT_DUCKDB=/tmp/heat-economics-final-local-check.duckdb`: passed, 76/76 dbt items.
- `make test`: 111 passed, 3 opt-in local-data checks skipped, 2 slow checks deselected.
- `make test-slow`: 113 passed, 3 opt-in local-data checks skipped.
- `make transpile-check`: 56 compiled models, 0 portability issues.
- `make web-build`: passed; Overview, State profile, and Heat & grid prerendered.
- `make web-lint` and `make lint`: passed.
- Rebuilt the real aggregate snapshot from local inputs; composite/rank fields are absent.

**Not completed in this session**
- `make setup` was not rerun because an existing Python 3.11 virtual environment was already present.
- `make web-dev` could not bind a local port in the restricted execution environment, so screenshots are stale after the final UI cleanup and must not be committed as current captures.
- Snowflake remains deferred. CEA source provenance, official PLFS RSE comparison, and formal map-source validation remain open.

## 2026-11-11 (session 6) — final calculation audit + freeze

**Changed (corrections from the 3-agent audit)**
- `tools/build_state_index.py` + `tools/build_district_index.py`: **AC directionality
  fixed** — `adaptive_capacity` now = 1 − scaled energy shortfall (was the deficit, which
  inverted the dashboard's "Low adaptive capacity"); `energy_shortfall` stored separately.
- `tools/build_district_index.py`: **rename bridge normalised** (multi-word renames were
  dead because `_norm` strips spaces); **cross-state homonyms excluded** (Bijapur,
  Bilaspur, Balrampur, Pratapgarh, Hamirpur, Aurangabad, Raigarh); spec B components
  (E_B, S_B) now persisted.
- `docs/research/final_calculation_freeze.md` (new): versioned METHODOLOGY-v1.0 with
  formulas, components, allocation, suppression, limitations, reproduction commands and a
  SHA-256 manifest.

**Tested**
- `pytest -m "not slow"` → 111 passed; `transpile_check` → 56 models, 0 problems;
  `npm run build` → 3 routes; `ruff` clean.
- Independent recompute: composite == components to machine precision; AC corr −1.0;
  female LFPR 40.017/45.879/27.671 vs published 40.0/45.9/27.7.

**Audit findings (fixed)**
- HIGH: AC column held the shortfall deficit → dashboard inverted it (fixed).
- HIGH: multi-word rename bridge entries dead (fixed).
- HIGH: cross-state homonyms blended in district climate/index (excluded).
- Documented (not changed): WR variance vs full complex-survey estimator; AC=gated
  cooling data; warm-night baseline=IMD absent.

**Remains (external/gated)**
- NFHS cooling access; IMD 1991–2020; Appendix B RSE tables; TUS unit microdata.

## 2026-11-11 (session 5) — district-level index + QA fixes

**Changed**
- `geo/population_weights.py`: `build_district_weights` (area-weighted cell→district);
  deprecated centroid writer now targets `legacy_*` tables.
- `tools/build_district_climate.py` (new): `mart.heat_district_year` (728 districts).
- `tools/build_district_index.py` (new): `mart.heat_vulnerability_district` (321 districts,
  spec A + B retained); state-aware rename-bridged join; AC excluded not imputed.
- `tests/unit/test_population_weights.py`: district/state reconciliation test.
- `docs/research/research_readiness_report.md` (new).

**Tested**
- `pytest -m "not slow"` → 111 passed; `transpile_check` → 56 models, 0 problems.
- District↔state population reconcile Δ 0.004%; join 447/515 (87%); spec A↔B ρ=0.90.

**Findings (from QA sub-agent, fixed by lead)**
- Name-only join caused cross-state homonym cartesian products → now state-aware.
- AC median imputation contradicted "excluded not imputed" → now excluded.
- Spec B double winsorisation → removed.
- Deprecated centroid writer could overwrite area-weighted tables → now legacy_*.

**Remains**
- District AC source; district robustness (Dirichlet/LOO); dashboard district drill-down;
  TUS unit data; external data (NFHS/IMD/RSE tables).

## 2026-11-11 (session 4) — district-level estimates + exposure methodology

**Changed**
- `analysis/state_estimates.py`: added `compute_district_estimates` (bstrm='D' restriction,
  design-based SE, suppression n<100/RSE>25%).
- `tools/build_district_estimates.py` (new): writes `mart.plfs_district_estimates`
  (515 districts, 1,545 indicator rows) with names + suppression flags.
- `docs/research/exposure_methodology_report.md` (new): why Exposure dominates + the
  outdoor↔unpaid double-counting (r=0.70).
- `docs/research/electricity_validation_report.md`: state (anticipated) vs region (actual)
  shortfall are uncorrelated (ρ=0.142) — two different constructs.
- `docs/research/tus_methodology_note.md`: confirmed `Final Weight = MULT/100` from the
  local README_TUS_2024.docx.

**Tested**
- `pytest -m "not slow"` → 110 passed; `transpile_check` → 56 models, 0 problems.
- District estimates: 515 design-valid districts; lfpr suppressed 1/515, outdoor 34/515,
  unpaid 139/515 (median RSE 7.3%/6.2%/17.1%).
- Exposure: E ρ=0.813, S ρ=0.521, 1−AC ρ=0.036 with composite; outdoor↔unpaid r=0.70.

**Findings**
- District-level female labour is statistically viable for most design-valid districts.
- Exposure dominates because outdoor_share spans 0.8–84% and doubles-counts unpaid-helper
  (r=0.70); AC proxy is near-orthogonal to the ranking.
- The region PSP is actual energy-not-supplied; the state-mirror CSV's actual/anticipated basis is unverified. Their recorded values were uncorrelated (ρ=0.142), but this must not be described as a confirmed comparison of actual versus anticipated constructs.

**Remains**
- District-level climate/electricity aggregation (cell→district weights) for a district index.
- AC replacement (NFHS cooling access); frontend district drill-down + alternative-spec view.

## 2026-11-11 (session 3) — multi-agent: index robustness + TUS/geography/climate validation

**Changed**
- `analysis/robustness.py` + `tools/run_robustness.py` + `tests/unit/test_robustness.py`
  (new): Dirichlet 1,000-draw rank distributions, leave-one-out, AC sensitivity →
  `docs/research/robustness_report.md`.
- `geo/population_weights.py`: removed dead rename entries; documented the BIJAPUR
  cross-state collision (Chhattisgarh ~250k mis-assigned to Karnataka — minimal-error).
- Documentation from three read-only sub-agents (lead-written from findings):
  `tus_data_dictionary.md`, `tus_methodology_note.md`, `geographic_coverage_report.md`,
  `unresolved_mappings.md`, `climate_validation_report.md`, `electricity_validation_report.md`.
- `docs/research/agent_tracker.md` (new).

**Tested**
- `pytest -m "not slow"` → 106 passed (4 new robustness tests).
- Robustness: Exposure most influential (drop ρ=0.693); no-AC ρ=0.888; Odisha rank 2 @
  100% quartile stability; most sensitive states Jharkhand/HP/Rajasthan/Mizoram/Uttarakhand.

**Findings**
- Sub-agent found the BIJAPUR name collision (real bug, now documented).
- TUS: unit microdata absent; published 6.1/7.1 only; simultaneous activities each get
  full slot minutes; district TUS estimates unsupported.
- CEA CSV is 2020-01..2023-06 (filename "2019" is wrong); 34 codes + DVC + UTs-of-J&K.

**Remains**
- AC-source sensitivity (region-level vs no-AC); district-level index; TUS microdata;
  frontend adapters/toggles/tests.

## 2026-11-11 (session 2) — real-data provisional index + dashboard

**Changed**
- `analysis/state_estimates.py` (new): streaming state-level PLFS indicators (lfpr,
  outdoor_share, unpaid_helper_share) with the official design-based SE, for women 15+.
- `tools/build_state_index.py` (new): assembles climate (area-weighted) × labour ×
  electricity into a **provisional 33-state composite index**, writes
  `mart.heat_vulnerability_index` and `web/public/data/snapshot.json` (real data,
  `meta.illustrative=false`).
- `tests/unit/test_state_estimates.py` (new): classification-helper tests.
- `web/lib/data.ts`, `app/page.tsx`, `app/state/page.tsx`: snapshot fields + "provisional"
  labelling instead of "illustrative".
- `docs/research/remaining_work.md` (new), `decision_log.md` (D11), `implementation_matrix.md`
  updated.

**Tested**
- `pytest -q -m "not slow"` → 106 passed, 3 skipped, 2 deselected.
- State estimator on real CSV: female LFPR 15+ by state recovers known patterns (Sikkim
  66.8% top, Delhi 13.2% bottom); median RSE 2.4–7.8%.
- `npm run build` → 3 routes prerendered with the real snapshot.
- Index ranking plausible: Odisha/Chhattisgarh/Rajasthan top (high unpaid-helper + heat).

**Remains**
- Index robustness (Dirichlet/LOO) and AC-source sensitivity; 3 states lack electricity.
- District-level index; mart layer consolidation; frontend adapters/toggles/tests.

## 2026-11-11 (session 1) — reconciliation + area-weighted population weights + CEA integration

**Changed**
- `tools/load_cea_state.py` (new): loads `raw.cea_energy_requirement_availability` from the state-level CEA CSV.
- `docs/contracts/cea_energy_requirement_availability.yaml` (new): contract with `provenance_status: to_be_confirmed`.
- `dbt/models/sources.yml`, `dbt/models/clean/clean_cea_energy_requirement_availability.sql`, `dbt/models/schema.yml`: CEA source + clean model (state_code_2d, entity_type, shortfall) + 3 data tests.
- `geo/population_weights.py`: **replaced centroid with area-weighted** cell→state weights (`build_state_weights` via overlay + exact_extract); added a curated 60-entry district→state override (`DISTRICT_STATE_OVERRIDES`) and fixed a latent `KADAPA(YSR)` normalization bug.
- `tools/build_weather_marts.py`: now uses area-weighted state weights; `tools/load_fixtures.py` gained a synthetic CEA fixture.
- `tests/unit/test_population_weights.py`: added resolution + area-weighted tests.

**Tested**
- `pytest -q -m "not slow"` → 103 passed, 3 skipped, 2 deselected.
- `dbt test --select clean_cea_energy_requirement_availability` (power DB) → 3 PASS.
- `tools.transpile_check` → 53 compiled models, 0 problems.
- Area-weighted state total 1,407.7M == district total; all 36 states covered (vs centroid: 1,290.8M and 5–6 states zero).

**Remains**
- Snowflake parity (no account).
- Real-data composite index mart + research-ready dashboard.
- Official Appendix B RSE tables; IMD; 19 Grid-India dates.

## 2026-11-10 — independent validation (prior session)

- `docs/research/independent_validation_report.md`, `evidence_register.csv`, `formula_registry.md`, `decision_log.md` written.
- PLFS RSE verified against 3 benchmarks (40.0/45.9/27.7); WorldPop centroid **rejected**; heat-index formula verified, input-pairing limitation flagged; index winsorisation corrected to p2/p98 + floor 0.01.
- `docs/claims_register.csv`: C002, C005 verified.

## 2026-11-08/09 — PLFS 2025 CSV + power/geo/index/frontend build-out (prior sessions)

- Official PLFS variance (`analysis/survey.py` n_column, `ingest/plfs_official.py`, `mart_plfs_estimates_2025.sql`); crosswalk (`geo/crosswalk.py`); climate/weather/index reference modules; Next.js frontend + snapshot; data dictionary + recommendations.
