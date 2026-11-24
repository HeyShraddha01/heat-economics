# Formula registry

Every analytical formula with its authoritative source, implementation location and test
evidence. Classification: VERIFIED / PARTIALLY VERIFIED / UNVERIFIED / REJECTED / EXPLORATORY.

## Survey weight

- **Formula:** `final weight = MULT / 100`.
- **Source:** MoSPI `README2025.docx` ("Final Weight = MULT/100").
- **Implementation:** `ingest/plfs.py::final_weight`, `dbt/macros/final_weight.sql`.
- **Evidence:** `tests/unit/test_plfs.py::test_weight_full_sample`; benchmark reproduction (40.0170% vs 40.0). **VERIFIED.**

## Usual-status classification

- **Formula:** employed ⇔ principal ∈ {11,12,21,31,41,51} or (principal ∈ 81–99 and subsidiary ∈ {11,12,21,31,41,51}); labour force = employed + principal 81. CWS: employed ⇔ 11–72; labour force ⇔ 11–82.
- **Source:** `docs/thesis_outline.md` §5.2 (matches NSS activity-status codes).
- **Implementation:** `ingest/plfs.py::classify_usual_status/classify_cws`; `dbt/models/clean/clean_plfs_person_2025.sql`.
- **Evidence:** rural/urban/CWS benchmarks reproduced. **VERIFIED.**

## Design-based variance (SRSWR ratio MSE)

- **Formula:** `MSE(R̂) = (1/X̂²) Σ_cells [nsc/(nsc−1)] Σ_i (score_i − scorē_cell)²`, `score_i = Σ_k weight·(y_k − R̂·x_k)` over the FSU, cells = stratum × sub-stratum × SSS.
- **Source:** Annual Report PLFS 2025, Appendix D (Annexure-VI), eq. 2.6.1.1; with-replacement form because the revamped 2025 design selects FSUs by SRSWR.
- **Derivation (equivalence to Annexure-VI):** with `weight = MULT/100 = (N/n)(H/h)`, the Annexure deviation `N·Ŷ_stij − Ŷ_stj` reduces to `n·score_i`, and `[1/(n(n−1))] Σ n²(score_i − scorē)² = [n/(n−1)] Σ(score_i − scorē)²`.
- **Implementation:** `analysis/survey.py::ratio_estimate(n_column=...)`; `dbt/models/mart/mart_plfs_estimates_2025.sql`; `tools/plfs_rse_validation.py`.
- **Evidence:** SQL↔Python to 1e-9/1e-6; synthetic CI coverage ≈92–94%; real-data deff ≈3.96. **VERIFIED** (methodologically); official Appendix B RSE comparison pending.

## Heat index (NWS Rothfusz)

- **Formula:** Rothfusz regression `HI = -42.379 + 2.04901523·T + 10.14333127·RH − 0.22475541·T·RH − 0.00683783·T² − 0.05481717·RH² + 0.00122874·T²·RH + 0.00085282·T·RH² − 0.00000199·T²·RH²`, with low-RH (RH<13%, 80≤T≤112) and high-RH (RH>85%, 80≤T≤87) adjustments, and the simple Steadman form when `(HI+T)/2 < 80`.
- **Source:** https://www.wpc.ncep.noaa.gov/html/heatindex_equation.shtml (verified this session); regression error ±1.3 °F (weather.gov/ama/heatindex).
- **Implementation:** `analysis/heat.py::heat_index_f/c`; `dbt/macros/heat_index.sql`.
- **Evidence:** `tests/unit/test_heat.py::test_matches_nws_chart`; independent re-verification of the worked example (100 °F/55 % → 124 °F). **VERIFIED.**
- **Caveat:** the *input pairing* (Tmax + daily-mean RH2M) can overstate the afternoon heat index; see `docs/research/climate_validation_report.md`. The threshold-day count is an upper-bound proxy, not a validated heat dose.

## Heat day / warm night

- **Formula:** heat day = day with HI ≥ 41 °C (NWS "danger"); the current project measure counts nights with `Tmin ≥ 25 °C` as a fixed sensitivity threshold. It is not a cell-specific 1991–2020 percentile.
- **Source:** `docs/thesis_outline.md` §5.3.
- **Implementation:** `analysis/climate.py`; `tools/build_weather_marts.py`.
- **Evidence:** `tests/unit/test_climate.py`. **PARTIALLY VERIFIED** — the fixed 25 °C count is implemented and tested; an IMD 1991–2020 baseline is not present.

## Vulnerability index

- **Formula (implemented):** normalize heat days and 25 °C warm nights separately with p2/p98 winsorisation and min-max scaling, then average them equally to get `climate`. Exposure is `E = climate × raw PLFS outdoor_share`; the share already lies in [0,1], and the product is not min-maxed a second time. Sensitivity is the p2/p98 winsorised min-max of `unpaid_helper_share`. Adaptive capacity is `AC = 1 − normalized_energy_shortfall`. The locally calculated composite is `max((E × S × (1 − AC))^(1/3), 0.01)`; the 0.01 floor applies after aggregation, so zero component values remain valid. Robustness uses 1,000 Dirichlet draws and leave-one-out analysis.
- **Source:** `docs/thesis_outline.md` §5.5–5.6.
- **Implementation:** `analysis/index.py`.
- **Evidence:** `tools/build_state_index.py` follows the transformations and final-score floor described above. The local calculation is reproducible, but composite scores and ranks are withheld from the dashboard snapshot pending the separate composite calculation/input review. This does not independently validate the proxy constructs or source provenance.

## Threshold (demand–temperature)

- **Formula:** `demand = α + β·max(T − τ, 0) + ε`, τ grid-searched 18–34 °C (0.5 °C steps), minimum SSE.
- **Source:** `docs/thesis_outline.md` §5.4.
- **Implementation:** `analysis/climate.py::threshold_model`.
- **Evidence:** `tests/unit/test_climate.py::test_threshold_model_recovers_hinge`. **VERIFIED** (logic only; real data pending).
