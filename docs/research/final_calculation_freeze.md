# Final calculation freeze

**Version:** `METHODOLOGY-v1.0` (2026-11-11)

> **Historical freeze record:** this captures the methodology record as of 2026-11-11. It predates the user decisions recorded in `decision_log.md` on 2026-11-24 and is not the sole authority for current approval status. The current builder multiplies normalized climate by the raw outdoor-work share and does not normalize the exposure product again; this is the implemented Spec A recorded in D11. The historical normalization summary below refers to input measures, not a second normalization of E.

This document freezes the calculations and methodology. After this point, no formula,
weight, indicator definition, normalisation, suppression rule or geographic-allocation
method may change without a documented methodology revision (new version, rationale,
impact analysis). A newly discovered critical error may be corrected only as a formal
exception that supersedes this version transparently.

## 1. Source datasets

| Dataset | Local path / table | Period | Notes |
|---|---|---|---|
| PLFS 2025 person CSV | `data/raw/plfs/Data_in_CSV/cperv12025.csv` | Calendar 2025 | official layout; `MULT/100` weight |
| NASA POWER | `raw.power_daily_cell` | 2010-01–2026-03 | 3,651 cells, daily Tmax/Tmin/RH2M |
| WorldPop 2020 | `data/raw/worldpop/ind_ppp_2020_constrained.tif` | 2020 | population **counts** (not density) |
| geoBoundaries ADM2 | `data/raw/geoboundaries/IND_ADM2_2021/` | 2021 | 735 district features |
| LGD districts | `data/raw/lgd/ogd_districts_accessed_2026-11-08/lgd_districts.csv` | — | 785 rows, 36 states |
| CEA PSP (region) | `raw.cea_power_supply_monthly` | Apr 2019–Dec 2025 | actual energy-not-supplied |
| CEA state CSV | `data/raw/cea/energy_requirement_availability_2019_2023.csv` | 2020-01–2023-06 | requirement/availability labels in an unverified mirror; source, units and actual/anticipated basis unconfirmed; proxy only |
| Grid-India | `raw.grid_india_psp_daily` | 2025 | 19 dates missing |
| TUS 2024 (published) | `dbt/seeds/tus_2024_published.csv` | 2024 | tables 6.1/7.1; unit microdata gated |

## 2. Variable definitions

- **lfpr** (women 15+, usual status): in-labour-force / all women; employed ⇔ principal ∈
  {11,12,21,31,41,51} or (principal 81–99 and subsidiary ∈ work codes); labour force =
  employed + principal 81.
- **outdoor_share**: employed women whose industry (NIC 01/41/42/43) or status (casual
  41/51) is outdoor/informal / employed women.
- **unpaid_helper_share**: employed women with status 21 (unpaid family helper) / employed.
- **heat_day**: population-weighted daily heat index ≥ 41 °C (NWS "danger").
- **warm_night**: Tmin ≥ 25 °C (sensitivity variant; not the 1991–2020 baseline).
- **energy_shortfall**: (requirement − availability)/requirement, local CEA-mirror fields; units and actual/anticipated basis unconfirmed, proxy only.
- **adaptive_capacity**: 1 − scaled energy shortfall (0–1, higher = better).

## 3. Formulas

- Heat index: NWS Rothfusz regression + low-RH/high-RH adjustments (verified vs
  wpc.ncep.noaa.gov).
- Survey ratio: `R = Σ weight·y / Σ weight·x`.
- SRSWR ratio-MSE: `MSE = (1/X̂²) Σ_cells [NSC/(NSC−1)] Σ_i (score_i − scorē)²`,
  `score_i = Σ_k weight·(y_k − R·x_k)` over the FSU×SSS; `SE = √MSE`; `RSE = SE/R`.
- Population-weighted daily mean: `Σ pop·x / Σ pop` over the cells.
- Winsorised min-max: winsorise at p2/p98, then `(x − min)/(max − min)`.
- Composite: `max((E × S × (1 − AC))^(1/3), 0.01)` (equal-weight geometric mean; floor applies to the final score, not separately to the components).

## 4. Transformations / normalisation

Input measures are winsorised p2/p98 then min-max to [0,1]; valid zero component values remain
zero; adaptive capacity = 1 − scaled shortfall; composite score floored at 0.01 after
aggregation; `MULT/100` = final weight; `-999 → NULL` for NASA
missing; heat index from Tmax + daily-mean RH (upper-bound caveat).

## 5. Index components

- **Exposure** (spec A): `climate × outdoor_share`, `climate = 0.5·minmax(heat_days) +
  0.5·minmax(warm_nights)` (2015–2025 means). **(spec B):** `climate` only.
- **Sensitivity** (spec A): `minmax(unpaid_helper_share)`. **(spec B):** combined
  `minmax(0.5·minmax(outdoor) + 0.5·minmax(unpaid))`.
- **Adaptive capacity**: `1 − minmax(energy_shortfall)`.
- **Weights**: equal within component; geometric aggregation (exponent 1/3).

## 6. Geographic allocation

Area-weighted cell→state and cell→district (cell box ∩ polygon, WorldPop population
exact-extracted per overlap). District↔state population totals reconcile (Δ 0.004%).
Cross-state homonymous district names (Bijapur, Bilaspur, Balrampur, Pratapgarh,
Hamirpur, Aurangabad, Raigarh) are excluded from the district index, not blended.

## 7. Survey estimation

Official 2025 revamped design (SRSWR FSU selection) ⇒ with-replacement ratio-MSE with the
`NSC` finite-population correction at FSU×SSS level. `Zst/Caph/Smallh` are inside `MULT`.
District estimates restricted to `bstrm`='D' districts. This is the documented WR
estimator for the 2025 design — it is **not** a full Taylor-linearised complex-survey
variance estimator (void-stratum merging is not applied; 0 singleton cells observed).

## 8. Missing data / suppression

- Suppression: `n < 100` (unweighted denominator) or `RSE > 25%`.
- Missing electricity: excluded (not imputed); 3 states (J&K, Ladakh, Andaman) excluded.
- Missing climate: districts with no raster overlap excluded; no interpolation.

## 9. Final index specifications

- **Spec A** (baseline): E = climate×outdoor, S = unpaid_helper_share.
- **Spec B** (documented sensitivity alternative, not the user-selected current specification):
  E = climate, S = combined labour structure. Spec A↔B Spearman = 0.90 (state) / 0.90
  (district). The user chose to retain the existing Spec A and both measures for this version;
  see decision log D5/D12.
- State index: 33 states. District index: 321 districts (after suppression + exclusions).

## 10. Known limitations

- AC proxy = unverified state-mirror shortfall (ρ=0.14 vs actual region shortfall); not
  cooling access; NFHS cooling data gated.
- Warm nights = 25 °C sensitivity, not the 1991–2020 baseline (IMD absent).
- Supporting evidence and the user's decision to retain the AC proxy, both labour indicators,
  and the 25 °C sensitivity threshold are documented in
  [`indicator_decisions_and_sources_2026-11-24.md`](indicator_decisions_and_sources_2026-11-24.md).
- Heat index uses Tmax + daily-mean RH (upper bound).
- 87% of design-valid labour districts join climate (renames + sub-grid gaps).
- Not externally validated: Appendix B RSE tables, IMD, NFHS not obtained.

## 11. Reproduction commands

```
make build                      # synthetic PLFS dbt pipeline
make power-build power-reports-build cea-state-build   # NASA + CEA + Grid
.venv/bin/python -m tools.build_weather_marts           # state climate
.venv/bin/python -m tools.build_district_climate        # district climate
.venv/bin/python -m tools.build_district_estimates      # district labour
.venv/bin/python -m tools.build_state_index             # state index + snapshot
.venv/bin/python -m tools.build_district_index          # district index
.venv/bin/python -m tools.run_robustness                # robustness
.venv/bin/python -m pytest -q -m "not slow"             # tests
```

## 12. Verification results (2026-11-11)

- Female LFPR 15+ reproduced vs published: all-India 40.017% (40.0), rural 45.879%
  (45.9), urban 27.671% (27.7); deff ≈ 3.96.
- District↔state population reconciliation Δ 0.004%.
- Composite recomputed from components to machine precision (0.00e+00).
- AC directionality corrected (adaptive_capacity = 1 − shortfall, corr −1.0).
- `pytest -m "not slow"` → 111 passed; `transpile_check` → 56 models, 0 problems;
  `npm run build` → 3 routes prerendered.

## 13. Unresolved issues (documented, not silently changed)

- Full complex-survey variance (void-stratum merging) vs the WR estimator.
- Adaptive-capacity source (NFHS cooling access) — gated.
- Warm-night 1991–2020 baseline — IMD absent.
- District AC is state-level (no district electricity).

## SHA-256 manifest (methodology files)

```
5e39a5d2 analysis/state_estimates.py
4c6fe08e analysis/index.py
718d52c6 analysis/heat.py
523b1519 analysis/weather.py
ee88fc22 geo/population_weights.py
aa79f4af geo/crosswalk.py
cb189381 tools/build_state_index.py
707a5dba tools/build_district_index.py
2f59b910 tools/build_district_climate.py
d717e9b6 tools/build_district_estimates.py
9b99f405 data/raw/cea/energy_requirement_availability_2019_2023.csv
```
