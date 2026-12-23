# Where Heat Meets Women's Work: A State and District Heat-Exposure Index for Women Workers in India

*Thesis / long-form report outline. Each section says what to write, the facts already established, and what is still pending. Items marked **[PENDING]** need results from the real-data run. Items marked **[VERIFY]** come from secondary sources and must be checked against the primary document (see `docs/claims_register.csv`) before publication.*

> **Current scope note (2026-11-24):** this is a research outline, not a report of completed findings. For the current local implementation, follow `docs/research/implementation_matrix.md`. The chosen 33-state index is provisional; Snowflake, public deployment, and the policy brief remain later work. The current specification retains CEA state shortfall as a provisional adaptive-capacity proxy, both labour indicators, and the fixed `Tmin ≥ 25°C` sensitivity count; see `docs/research/decision_log.md`.

Author: [AUTHOR] · Draft outline: 17 October 2026

---

## Abstract (write last, 200–250 words)

Cover, in this order:
1. **Problem:** women's employment in India is growing fastest in the most heat-exposed kinds of work, and heat is intensifying, especially at night.
2. **Gap:** no national, state- or district-level view links heat exposure to women's work.
3. **What we built:** a reproducible pipeline and a composite index of exposure, sensitivity and adaptive capacity, from PLFS microdata, NASA POWER/IMD climate data, Grid-India/CEA power data and MGNREGA records.
4. **Method highlights:** survey-weighted estimates with design-based standard errors and suppression rules; population-weighted climate aggregation; threshold models of demand versus temperature; index robustness via Monte Carlo weighting.
5. **Findings:** [PENDING] the top-ranked states and how stable their ranks are, the night-demand result, and the usual-status vs weekly-status gap.
6. **Implication:** gender-responsive heat action plans. Framed as association, not causation.

---

## 1. Why: motivation and problem statement

### 1.1 Women are entering work fast, but in heat-exposed jobs
- **Participation is rising.** Female labour-force participation (15+, usual status) was about 30% in 2019-20 and 40.0% in 2025. Rural: about 33% to 45.9% **[VERIFY: C001, C002, C008, C009]**.
  - Write: the 2025 PLFS uses a new sample design, so comparisons with earlier years cross a design break. Rural female LFPR was reportedly 47.6% in 2023-24, so 2025 is a slight fall, not a continuing rise **[VERIFY]**.
- **The growth is in heat-exposed work:** agriculture, self-employment and unpaid family work.
  - Unpaid family helpers explain nearly half of the 2022-23 rise.
  - Self-employed share of rural women workers rose from 60% to 73% (2011-12 to 2023-24) **[VERIFY]**.
- **Heat already costs a great deal:** about 247 bn potential labour hours lost in 2024, 66% in agriculture and 20% in construction; about USD 194 bn in potential income **[VERIFY: C013]**.

### 1.2 Why now
- Record grid demand: 270.82 GW on 21 May 2026, vs about 180 GW in 2019 **[VERIFY: C017]**.
- Nights are warming about twice as fast as days (IEA, June 2026) **[VERIFY]**.
- Heat action plans cover about 250 cities/districts in 23 states. They were designed to prevent deaths, not to protect livelihoods.

### 1.3 The gap
- Existing evidence is small case studies: Ahmedabad (informal women), 11 Tamil Nadu districts, and Delhi-NCR platform and informal workers.
- One commentary reports that none of 50+ gender indicators links extreme heat to women's economic participation (single source) **[VERIFY: C012]**.
- We found no national state/district view combining heat, women's work composition and adaptive capacity.

### 1.4 Contribution (state as 3–4 bullets)
1. The first national, sub-national heat-exposure index specific to women workers, with published uncertainty.
2. A transparent, testable pipeline: every estimate traces to its source, its survey basis and its sample quality.
3. An analysis of night-time demand sensitivity, linking the grid to the household adaptive capacity of women's households.
4. Open methods and code; microdata stays private under its terms of use.

---

## 2. Research questions and hypotheses

**RQ1.** Where in India do high heat exposure, a large share of women in outdoor or informal work, and weak adaptive capacity coincide?
**RQ2.** How much does the choice of employment measure (usual status vs current weekly status) change the picture of women's work?
**RQ3.** How does electricity demand respond to heat, and is night-time demand more sensitive in states with more warm nights?
**RQ4.** Does women's participation in MGNREGA shift in peak-heat months?

Hypotheses (tests, not claims; report null results as null):
- **H1:** rural states with fast recent gains in female participation (Bihar, Uttar Pradesh, West Bengal) fall in the top quartile of the index.
- **H2:** women's MGNREGA person-days, or their share, change in April–June relative to January–March, within district.
- **H3:** the night-demand response per °C is steeper where warm nights are more frequent (rank correlation).

Write: why each matters for policy, and what result would falsify each hypothesis.

---

## 3. What: scope and deliverables

- **Geography:**
  - Districts where PLFS samples meet the publication rules (n ≥ 100 women aged 15+, RSE ≤ 25%).
  - Otherwise NSS region, then state.
  - Every output records the geography level it uses and why.
- **Time:** climate 2010–2025 (index uses the 2015–2025 mean); PLFS calendar 2025; MGNREGA 2014-15 to 2025-26; grid data 2019–2026 (subject to availability).
- **Deliverables:**
  1. A reproducible database with RAW → CLEAN → MART layers, built locally on DuckDB and in Snowflake.
  2. An interactive dashboard: a Next.js app for signed-in users on Snowflake App Runtime, plus a public static snapshot.
  3. A two-page policy brief for heat action plan planners.
  4. A repository with README, data dictionary, claims register and decision records.
- **Out of scope:** causal identification, forecasting, and individual-level prediction.

---

## 4. Data

Write one subsection per source using the table below. For each, give coverage, resolution, access, licence and known traps.

| Source | Used for | Resolution | Access / licence | Known issues |
|---|---|---|---|---|
| PLFS unit-level, calendar 2025 (MoSPI) | Women's participation, status, industry, earnings | Person; district stratum from 2025 | Free registration on microdata.gov.in; no redistribution | Official README final weight is `MULT / 100`; about 1,470 persons per district per year |
| PLFS reports and monthly bulletins | Benchmarks for validation | State / national | Public | Usual vs weekly status; design break in 2025 |
| Time Use Survey 2024 | Unpaid care minutes | State | Published tables (unit data unconfirmed) | 289 vs 88 min is ages 6+; 305 is ages 15–59. Don't mix them |
| MGNREGA, data.gov.in “District-wise MGNREGA Data at a Glance” | District-month FY 2025–26; women's programme persondays and other administrative measures | District × month; cumulative FYTD values | Acquired/consolidated; partial coverage: 30 states/UTs, 555 districts, not nationwide | NREGA `state_code + district_code`; never join by name. Undated snapshots, cumulative figures, four flags and interpretation limits documented in `docs/MGNREGA_FY2025_26_guide.md`. Do not assign an index dimension or combine denominators with PLFS without approval. NASA POWER has daily date coverage through March 2026; no district join has been performed. |
| NASA POWER daily API | Tmax, Tmin, RH, wet bulb, dew point | 0.5° × 0.625° grid, daily | Acquired 2010–2025 plus January–March 2026; five parameters, 11 tiles | Regional endpoint: 1 parameter per call, ≤ 10° × 10°; −999 = missing; no heat-index parameter. Original files and hashes are under `data/raw/nasa_power/`; cell-day consolidation is in `data/power_analytics.duckdb`. Long-run thesis trend scope remains 2010–2025. |
| IMD gridded (imdlib) | Cross-check of temperatures | 1° temperature, 0.25° rain | Open | Coarse (about 110 km) |
| NOAA GHCN-D (Snowflake Marketplace) | Station cross-check | Stations | Free tier, about 3-month lag | India TMAX coverage unknown |
| Grid-India daily PSP reports | State maximum demand, energy met | State × day (PDF) | Public; may need an Indian network | Evening-peak demand possibly only at regional level |
| CEA power supply position | Shortages, peak deficit; validation | State × month | PDF / India Data Portal mirror (API now needs login) | Mirror covers about 2019–2023 |
| WorldPop 2020, 100 m | Population weights | 100 m raster | Open | Mismatch with census year |
| geoBoundaries ADM2 / Datameet, LGD codes | Boundaries and code crosswalk | District | ODbL / CC BY | PLFS, MGNREGA and Census codes differ |

Write a "definition traps" box covering:
- Usual status (ps+ss, 365 days) vs current weekly status (7 days).
- The two age bases in the Time Use Survey.
- Survey weights vs raw counts.
- The 2025 design break.

---

## 5. How: methodology

### 5.1 Pipeline architecture
- **Layers:**
  - RAW: as received, with parsed columns only.
  - CLEAN: typed and coded, with weights and classification flags.
  - MART: estimates, index and validation tables.
- **Tooling:**
  - Python for ingestion and geospatial work.
  - dbt for SQL transformations.
  - The same models run on DuckDB (local) and Snowflake (cloud).
- **Every step is scripted,** so the 30-day trial can be rebuilt from scratch with one command.
- Figure: a pipeline diagram from sources to RAW, CLEAN and MART, then to the snapshot and the app.

### 5.2 Survey estimation (Module B)
- **Final weight:**
  - Apply the official PLFS README convention: `MULT / 100`.
  - Do not rescale weights to match an external population projection; validate labour estimates against official published benchmarks.
- **Status classification:**
  - Usual status: employed if the principal status is 11–51, or the principal status is 81–99 and the subsidiary status is 11–51. Labour force = employed + principal status 81.
  - Weekly status: employed if codes 11–72; labour force if 11–82.
  - Status groups: 11 own-account, 12 employer, 21 unpaid helper, 31 regular, 41/51 casual.
- **Outdoor/informal proxy:** NIC 01 (agriculture) or 41–43 (construction), or casual labour.
- **Estimator:**
  - Ratio estimator with Taylor-linearised standard errors.
  - PSU totals within strata, with-replacement approximation.
  - Domains are handled by zero-filling PSU scores.
- **Publication rules:** suppress if n < 100 or RSE > 25%; flag "caution" for RSE 15–25%.
- Write: why design-based inference matters, and why raw counts are never reported.

### 5.3 Climate processing (Module A inputs)
- **Population weighting:** WorldPop is aggregated to the POWER grid and intersected with district polygons to give cell→district weights. Districts take weighted means, and states take weighted means of their districts. Contrast this with using one point per state.
- **Heat index:**
  - NWS Rothfusz regression with its low- and high-humidity adjustments, computed from Tmax and RH.
  - A heat day is a day with HI ≥ 41 °C (NWS "danger").
- **Warm nights (current project measure):** count nights with `Tmin ≥ 25°C` as a fixed sensitivity threshold. It is not a 1991–2020 local-percentile index; that would require an IMD baseline not currently present.
- **Trend methods:** an OLS slope helper exists; current state climate marts and dashboard series cover 2015–2025. A 2010–2025 trend result is not claimed by the current dashboard.

### 5.4 Heat and grid demand (Module A)
- **Threshold model:**
  - demand = α + β · max(T − τ, 0) + ε.
  - τ is found by grid search from 18 to 34 °C in 0.5 °C steps, keeping the τ with minimum SSE.
- **Day vs night:**
  - Maximum demand is modelled against Tmax.
  - Evening-peak demand is modelled against Tmin, at regional level if no state series exists.
- Output: the states/regions where night demand responds most to heat.

### 5.5 The heat-exposure index
- **Exposure (E, current specification):** the equal-weight normalized 2015–2025 heat-day and 25°C warm-night measures, multiplied by women’s outdoor-work share.
- **Sensitivity (S, current specification):** normalized unpaid-helper share among employed women. MGNREGA remains descriptive and is not an index input; TUS unit-level care estimates are not currently available for the index.
- **Adaptive capacity (AC, current provisional proxy):** one minus normalized CEA state energy shortfall. This is an assumed grid-adequacy proxy, not a direct measure of household cooling access. The local CEA file’s exact provenance, units, and actual-versus-anticipated basis remain unconfirmed.
- **Normalisation:** winsorise at p2/p98, then min-max scale to 0–1.
- **Aggregation:** the current provisional score is the cube root of E × S × (1 − AC), floored at 0.01 after aggregation. Components use p2/p98 winsorization and min-max scaling; the UI withholds the score/rank pending review.
- **Input periods:** climate 2015–2025, PLFS 2025, and CEA state shortfall 2020–2023; these are not a matched-year panel.
- **Geography fallback rule** and its documentation (§3).

### 5.6 Robustness of the index
- 1,000 Dirichlet weight draws, giving a median rank and a 90% interval.
- Alternative specifications: z-scores, arithmetic mean, and an alternative warm-night definition, compared by Spearman correlation.
- Leave one component out at a time; flag rank shifts > 10.

### 5.7 Illustrative lost-hours estimate
- Approximate WBGT ≈ 0.7·Tw + 0.3·T, combined with the ILO/Hothaps work-loss function.
- Labelled "modelled, illustrative"; used only for an order-of-magnitude comparison with the Lancet estimate.

---

## 6. Technologies, alternatives considered, and why

Write each as **Decision → Options considered → Choice → Rationale → Trade-off accepted**.

| Decision | Options considered | Chosen | Why | Trade-off |
|---|---|---|---|---|
| Where to build first | Snowflake from day 1; local first | **Local first (DuckDB), port later** | The 30-day / USD 400 trial clock starts only once the logic is proven; the same SQL runs on both engines; it's free to iterate | Porting work; dialect drift (handled by a transpile check and parity tests) |
| Transformation framework | dbt; SQLMesh; plain SQL scripts | **dbt (duckdb + snowflake adapters)** | Mature, built-in data tests and contracts, widely recognised for a portfolio | No automatic dialect transpiling, so we keep to a portable SQL subset plus a sqlglot CI check |
| SQL portability | Write Snowflake SQL and transpile; portable subset | **Portable subset** (CASE not IFF, COALESCE not NVL, no PIVOT, no ST_*) | sqlglot converts most but not all Snowflake SQL automatically; a subset avoids surprises | Slightly more verbose SQL |
| Geospatial joins | Snowflake GEOGRAPHY; DuckDB spatial; Python | **Python (geopandas / rasterio / exactextract) → weight tables** | DuckDB has only GEOMETRY; keeps SQL engine-neutral | Spatial logic lives outside SQL |
| Primary temperature source | NOAA (Marketplace); Weather Source; IMD; NASA POWER; HiTIC-India | **NASA POWER, with IMD and NOAA as cross-checks** | Free API, gridded, daily, humidity included; spike: 357 cells × 31 days, 0% missing, 0.5 s | Reanalysis rather than stations; coarse grid |
| Survey variance | Replicate weights; linearisation; bootstrap | **Taylor linearisation** | PLFS gives strata and PSUs, not replicate weights; it's standard and testable in SQL | With-replacement approximation |
| Index aggregation | Arithmetic; geometric; PCA weights | **Geometric (primary), arithmetic (robustness)** | Limits compensation between dimensions, as in standard vulnerability indices | Sensitive to near-zero values (floored at 0.01) |
| Normalisation | Min-max; z-score; ranks | **Winsorised min-max** | Readable 0–100 scale for planners | Sensitive to outliers (handled by winsorising) |
| Dashboard framework | Streamlit-in-Snowflake; React/JS | **React/JS (Next.js)** | Full design control, better charts and interaction, closer to production practice | More engineering than Streamlit |
| In-Snowflake hosting | Snowpark Container Services; Snowflake App Runtime; external hosting | **App Runtime (when a paid account exists) + public static snapshot** | App Runtime runs Next.js as an APPLICATION SERVICE with no containers to manage, using caller's rights and injected OAuth. Neither SPCS nor App Runtime is available on trial accounts, and both need a Snowflake login, so the public audience gets a static export | A paid account is needed for the live app; app node uptime is billed (suspend after demos) |
| Charts and maps | SVG/React charts; Vega-Lite; Observable Plot; MapLibre; deck.gl; Leaflet | **Project SVG/React charts + MapLibre GL** | Keeps the implemented chart components light and uses vector geography without a map key | Chart components are project-maintained |
| Map form | Geographic choropleth; tile grid | **State/UT choropleth for the overview** | Preserves the supplied geography and makes state selection direct | NWIC-derived boundaries are not verified as OVSF/1M/7; redistribution terms and overlay validation remain open |
| Testing | Ad hoc checks; layered tests | **pytest + dbt tests + synthetic fixture with planted truth + parity + Vitest/Playwright** | Proves estimators recover known values before real data arrives | Fixture maintenance |

Also write a short "what we didn't use and why" paragraph:
- The Marketplace is a supporting source, not the backbone, because of coverage and lag.
- Weather Source samples are mostly US ZIP codes and world cities.
- Ambee's licensing is unclear.
- SPCS isn't on trial accounts and requires viewers to sign in.

---

## 7. Testing and validation

### 7.1 Software verification (does the code do what we intended?)

The following describes the planned verification framework. Items marked as parity, adapter, or smoke-test targets are not claims that those test systems are implemented or that Snowflake has been built.
- **Unit tests:**
  - Heat index against NWS chart values (±1.5 °F); all branches.
  - Weight formula, both branches.
  - Table-driven tests of every status-code combination.
  - Golden-file tests of the PDF parser.
  - Crosswalk edge cases (renamed or split districts).
- **SQL ↔ Python equivalence:** each dbt model is checked against a Python reference implementation (estimates to 1e-9, SEs to 1e-6).
- **Synthetic PLFS fixture with planted truth:** 5 states × 20 districts, with strata, PSUs, households and PSU-level clustering.
- **Data tests:** ranges, accepted values, contracts, and "no unsuppressed high-RSE estimate".
- **Portability:** compiled models must transpile from DuckDB to Snowflake, and DuckDB and Snowflake outputs must match within tolerance.
- **Front end:**
  - The three data adapters (DuckDB, snapshot, Snowflake) return schema-valid data.
  - Suppressed values never render as 0.
  - A Playwright smoke test opens every view.

### 7.2 Concept validation (is the idea sound?)
- **Published-rate validation:** female LFPR is reproduced at 40.016962% vs 40.0%; rural LFPR at 45.879% vs 45.9%; and urban LFPR at 27.671% vs 27.7% (E002, verified within rounding). Female and rural WPR values (38.8% and 44.9%; C003/C004) remain unverified in the claims register. The separate design-based RSE comparison against MoSPI Appendix B remains open.
- **Weather:** POWER vs IMD at state-day level, r ≥ 0.90 and |bias| ≤ 2 °C; warm-night trend signs agree in ≥ 30 of 36 states/UTs.
- **Power:** Grid-India monthly energy within ±2% of CEA.
- **External validity:**
  - Ahmedabad and the Tamil Nadu study districts should rank in the upper half of exposure.
  - The modelled lost hours should be the same order of magnitude as the Lancet's 247 bn.
- **Claims register:** every published figure carries its source and verification status, and the build fails on unverified claims.

---

## 8. What we found

### 8.1 Results to date (engineering and feasibility, 17 October 2026)
- **Synthetic-data verification:**
  - The weighted population reproduces the planted total (200,655,868 vs 200,655,851; the gap is integer rounding of MULT).
  - State estimates of female LFPR all fall within 3 SE of the planted values.
  - 95% confidence intervals cover the truth 95.25% of the time over 400 intervals (200 seeds).
  - The weekly-status estimate falls below the usual-status estimate when subsidiary work is planted, as expected.
- **SQL portability:** all compiled models transpile from DuckDB to Snowflake with no banned constructs.
- **Feasibility spikes:**
  - NASA POWER: provisional GO (one 10° tile, one month, 0% missing).
  - SPCS: not available on trial accounts.
  - App Runtime: not available on trial accounts.
  - Grid-India and PLFS layout: pending.
- **Corrections to the source narrative** (write as a "data-quality exhibit"):
  - Time Use Survey: 289 vs 88 min applies to ages 6+; 305 applies to ages 15–59.
  - Rural female LFPR dipped from 2023-24 to 2025.
  - The 2025 PLFS design break makes comparisons with earlier years uncertain.
  - The quoted 1,696,741 PLFS records match no published file.

### 8.2 Empirical findings (local submission status, 7 December 2026)

1. **PLFS benchmark reproduction (verified within published rounding):** the streaming
   weighted estimator produces female LFPR 15+ usual status of 40.017% all-India,
   45.879% rural, and 27.671% urban, compared with published 40.0%, 45.9%, and 27.7%.
   This verifies point-estimate reproduction only. The official MoSPI Appendix B
   Table (1RSE) workbook is now available locally; its all-India female LFPR RSEs are
   0.45% rural, 0.68% urban, and 0.38% rural+urban. State-by-state comparison remains
   blocked until matching aggregate rows from `mart_plfs_estimates_2025` are exported.
   The variance method is documented as the project's SRSWR/NSC ratio-MSE
   approximation, not a full complex-survey estimator.
2. **Labour-structure overlap (descriptive, project-derived):** across the 33 joined
   states in the provisional index inputs, outdoor-work and unpaid-family-helper shares
   correlate at Pearson `r = 0.70` and Spearman `ρ = 0.74`. This supports retaining the
   overlap caveat; it does not establish that either measure causes heat exposure or
   worker vulnerability.
3. **Index ranks:** the project has a calculated 33-state provisional composite and a
   1,000-draw weight-uncertainty report. These are internal outputs conditional on the
   current indicators and the unverified CEA proxy, and are not externally validated.
   Do not treat the rank ordering or quartile stability as a validated empirical result
   or policy score. The local brief may state this limitation but should not lead with
   provisional ranks.
4. **Other requested findings remain open:** usual-status versus weekly-status state
   gaps, heat trends per decade, grid threshold/slope models, and modelled lost hours
   have not been established in the current verified project outputs. MGNREGA remains
   descriptive only; the current evidence does not support the proposed causal or
   seasonal hypothesis tests.

**External inputs still required:** aggregate state rows from `mart_plfs_estimates_2025`
for the RSE comparison; original CEA source report/table and unit/basis notes; IMD daily
1991–2020 gridded baseline for a local warm-night anomaly measure; unit-level TUS data
only if a future gated analysis is authorized and terms permit it. Restricted PLFS unit
microdata are not included in deliverables.

---

## 9. Discussion

- **Interpretation:** describe co-occurring heat exposure and women’s work indicators alongside the provisional grid-adequacy proxy; do not claim household cooling access or causal effects.
- **Policy levers** (conditional on findings):
  - Heat-adjusted MGNREGA work hours and on-time pay.
  - Targeting of cool roofs.
  - Night-time grid capacity and storage.
  - Parametric heat insurance for informal women workers.
  - Gender indicators in heat action plans.
- **Who should use what:** planners use the index and fallback levels; researchers use the open pipeline.

## 10. Limitations and ethics

- Associations only, never causal claims; a banned-causal-verb lint covers the brief and UI.
- Sample size limits district estimates; suppression and fallback are shown openly.
- Reanalysis temperature isn't the temperature workers experience; there's no workplace WBGT.
- The adaptive-capacity proxies are weak; the AC data source isn't settled.
- Code crosswalks may misassign districts that were renamed or split.
- Microdata terms: no redistribution and no re-identification; aggregate outputs only.
- Risk of stigmatising states with high scores; frame the index as a planning aid.

## 11. Reproducibility

- **Commands:** `make setup build test transpile-check`, then `make sf-rebuild && make sf-parity`.
- **Versioning:** snapshots record the git SHA, build time and row counts.
- **Cost record:** credits used, from `docs/cost_log.csv` and App Runtime compute history.

## 12. Future work

- Panel analysis once more PLFS rounds use the 2025 design.
- Station-based or 1 km thermal indices (e.g. HiTIC-India).
- Causal designs: event studies around heatwaves using monthly PLFS.
- Better data on cooling and appliance ownership. Sources disagree: 4.9% of households vs 24 units per 100 households.

---

## Appendices
- **A.** Claims register (`docs/claims_register.csv`) with verification status.
- **B.** PLFS status-code table and weight formula.
- **C.** Data dictionary (generated from dbt docs and contracts).
- **D.** Phase 0 feasibility record (`docs/adr/0001-phase0-spikes.md`).
- **E.** Index sensitivity tables.
- **F.** Dashboard screenshots: overview, state profile, heat and grid.

## Key sources (verify before citing)
- [PLFS microdata portal](https://microdata.gov.in/NADA/index.php/catalog/292)
- [PLFS Annual Report 2025 press note](https://www.mospi.gov.in/uploads/latestReleases/latest_release_1774607827733_3e8964a9-268b-4cc9-ad65-cfc8a9e32f08_Press_note_AR_PLFS_2025_23032025_V2.1_26032026_final.pdf)
- [PLFS monthly bulletin, Sept 2026](https://www.mospi.gov.in/uploads/latestReleases/latest_release_1792060004197_6c3ba64d-1853-4b3d-98fb-d750d5ec8a5d_Monthly_Press_note_PLFS_Sep_2026.pdf)
- [Time Use Survey 2024 press release](https://mospi.gov.in/sites/default/files/press_release/PR_TUS_25022025.pdf)
- [NASA POWER daily API](https://power.larc.nasa.gov/docs/services/api/temporal/daily/)
- [imdlib](https://imdlib.readthedocs.io/en/latest/Usage.html)
- [geoBoundaries](https://www.geoboundaries.org/)
- [WorldPop India](https://hub.worldpop.org/geodata/summary?id=49804)
- [IEA: India's electricity demand grows at night](https://www.iea.org/commentaries/india-s-electricity-demand-grows-at-night-managing-rising-cooling-demand)
- [Snowflake App Runtime](https://docs.snowflake.com/en/developer-guide/snowflake-app-runtime/about-snowflake-app-runtime)
- [SPCS tutorial prerequisites](https://docs.snowflake.com/en/developer-guide/snowpark-container-services/tutorials/common-setup)
- [Extreme heat and women's work (eNewsroom)](https://enewsroom.in/climate-crisis-impact-on-womens-work-in-india/)
