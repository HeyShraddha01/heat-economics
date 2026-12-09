# Decision log

Decisions affecting research methodology, with alternatives, rationale, assumptions,
limitations and approval status. Status: **APPROVED** (in authoritative docs) / **PROPOSED**
(evidence-based, awaiting sign-off) / **REJECTED** / **SUPERSEDED**.

## D1. PLFS variance: with-replacement (SRSWR) FPC = NSC/(NSC−1)
- **Decision:** use the with-replacement ratio-MSE with `NSC` finite-population correction at FSU×SSS level.
- **Alternatives:** without-replacement FPC `(1 − n/N)`; design-based via official multiplier algebra.
- **Rationale:** the revamped 2025 design selects FSUs by SRSWR (README/Annual Report), so the `(N−n)/(N−1)` factor collapses; `Zst/Caph/Smallh` are already inside `MULT`, only `NSC` enters the variance.
- **Assumptions:** no void/second-stage-stratum casualty adjustment; NSC constant within a design cell.
- **Limitations:** normal (not t) quantile; degrees of freedom not reported.
- **Status:** APPROVED (ADR 0001 S3; verified against 3 published benchmarks).

## D2. District estimates only where Bstrm starts "D"
- **Decision:** district-level estimates are design-valid only when `bstrm LIKE 'D%'`; otherwise NSS-region/state.
- **Alternatives:** publish district regardless; drop districts entirely.
- **Rationale:** district is the basic stratum only for "D" strata; "N" strata are designed for NSS-region precision.
- **Assumptions:** no post-hoc pooling across strata.
- **Status:** APPROVED (implemented as `district_design_valid`).

## D3. WorldPop aggregation: centroid → area-weighted (RESOLVED)
- **Decision (previous):** assign each POWER cell to the district containing its centroid.
- **Alternatives:** area-weighted population (exact-extract per polygon); population-weighted cell split across polygons.
- **Evidence against centroid:** median 31% (district) / 15% (state) relative error; 75 districts >100% off; 5 small states/UTs zero.
- **Resolution (2026-11-11):** **implemented area-weighted** cell→state weights (`geo.population_weights.build_state_weights`, cell box ∩ state polygon + exact_extract). All 36 states now have population; total 1,407.7M matches the district total. A curated 60-entry district→state override handles renames/romanisations. The centroid tables (`cell_district_weight`, `district_population`) are retained but deprecated.
- **Still open:** district-level cell→district weights and the PLFS↔geo join (needed only if a district-level index is pursued).

## D4. Adaptive-capacity indicator: CEA electricity shortfall
- **Decision (2026-11-24):** retain the state electricity-shortfall indicator as a provisional adaptive-capacity proxy. The project assumption is that lower electricity shortfall can support greater capacity to cope with heat.
- **Transformation:** `adaptive_capacity = 1 − normalized_energy_shortfall`; the capacity-related vulnerability term is `1 − adaptive_capacity`.
- **Alternatives:** household cooling access / appliance ownership (NFHS); measured service duration and reliability; other capacity indicators.
- **Supporting evidence:** World Bank climate guidance treats electricity adequate to operate cooling and ability to pay for cooling energy as relevant to heat adaptive capacity. India research links heat burden with household cooling ownership and electricity service quality. These support the concept, not the local CEA file.
- **Limitations:** the local state CSV’s exact source, units and actual-versus-anticipated basis remain unconfirmed. The CSV header has no such metadata; the exact source report, unit/scaling note and definition must be provided. State grid adequacy is not household electricity access, reliability, affordability, cooling ownership or occupational heat protection.
- **Status:** USER-APPROVED TO RETAIN AS A PROVISIONAL ASSUMPTION; source provenance and construct validation remain open. Full rationale and citations: `indicator_decisions_and_sources_2026-11-24.md`.

## D5. Outdoor-work indicator placement and labour indicators
- **Decision (2026-11-24):** retain both `outdoor_work` share and `unpaid_helper_share` in the project’s labour indicators, as separate measures.
- **Interpretation:** outdoor-work share describes selected work context; unpaid-helper share describes employed women’s contributing unpaid family-worker status. The latter is not unpaid domestic or care work.
- **Observed overlap:** Pearson `r = 0.70`; Spearman `ρ = 0.74`. The measures may give related agriculture and unpaid-family work patterns additional weight. This limitation is accepted for this version and must remain documented.
- **Formula placement:** no formula or indicator placement changed in this decision. Spec A and the alternative specification remain documented in `final_calculation_freeze.md` and `exposure_methodology_report.md`.
- **Status:** USER-APPROVED TO RETAIN BOTH INDICATORS; model placement and overlap remain transparent, provisional modeling choices. Full rationale and citations: `indicator_decisions_and_sources_2026-11-24.md`.

## D6. MGNREGA in the composite index
- **Decision:** exclude from the index; use for descriptive seasonality only.
- **Alternatives:** include person-days as a sensitivity component.
- **Rationale:** person-days = programme take-up, rationed, endogenous to shocks; not total employment or heat exposure.
- **Status:** APPROVED (exclusion), consistent with audit finding.

## D7. Warm-night baseline
- **Decision (2026-11-24):** retain the fixed `Tmin ≥ 25 °C` count as a heat/sleep sensitivity measure.
- **Rationale:** Indian NCDC guidance, one Bhubaneswar mortality study and a global sleep study support 25 °C as a plausible sensitivity threshold. This evidence does not define a universal health threshold.
- **Alternatives:** local 1991–2020 90th-percentile warm-night index (requires IMD daily baseline); ETCCDI/Copernicus TN90p; tropical nights (`Tmin > 20 °C`).
- **Limitations:** 25 °C is a fixed project threshold, not a local anomaly or the standard percentile-based warm-night index. The official IMD baseline is absent from this project.
- **Status:** USER-APPROVED TO RETAIN AS A SENSITIVITY ASSUMPTION; clearly label it as `Tmin ≥ 25 °C`, not as a standard climatological warm-night index. Full rationale and citations: `indicator_decisions_and_sources_2026-11-24.md`.

## D8. Index normalisation (spec reconciliation)
- **Decision:** winsorise p2/p98, min-max, geometric-mean floor 0.01 (per thesis §5.5).
- **Implementation drift:** code previously used p5/p95 and floor 1e-9.
- **Status:** **IMPLEMENTED LOCALLY** — state builder and `analysis/index.py` use q=0.02 and floor the final composite score at 0.01 after aggregation; valid zero components are not individually floored. The public snapshot omits composite scores and ranks pending calculation and input validation; see `formula_registry.md`.

## D9. Frontend dependency majors (next 16, maplibre-gl 6)
- **Decision:** Next.js 16 is installed; MapLibre GL 6 remains a separate proposed major upgrade.
- **Status:** PARTIALLY IMPLEMENTED — current package uses Next.js 16 and MapLibre GL 4.7.1. Do not claim the MapLibre upgrade is complete.

## D10. CEA state-level CSV provenance
- **Decision:** retain `data/raw/cea/energy_requirement_availability_2019_2023.csv` in the data pipeline and use its normalized shortfall only as the explicit provisional proxy recorded in D4.
- **Rationale:** the local series covers 2020-01..2023-06, but its exact original file, units and actual-versus-scheduled/anticipated definition are not confirmed in the repository. The CSV itself has no publisher, unit, or basis information. The CEA LGBR report supports requirement/availability as a system-level concept but does not authenticate this local CSV.
- **Status:** integrated as an unverified mirror and retained only as an explicitly provisional proxy. This is a transparent assumption, not a verified source claim. See `indicator_decisions_and_sources_2026-11-24.md` and `electricity_validation_report.md`.

## D11. Provisional composite index (working specification)
- **Decision:** compute a state-level provisional index `HVI = (E × S × (1−AC))^(1/3)` with:
  - Exposure `E = climate × raw outdoor_share`, `climate = 0.5·minmax(heat_days) + 0.5·minmax(warm_nights)` (2015–2025 means). The outdoor-work share is not normalized again after the product;
  - Sensitivity `S = minmax(unpaid_helper_share)`;
  - Adaptive capacity `AC = 1 − minmax(energy shortfall %)` (CEA state CSV, 2020–2023 — provisional proxy);
  - the heat-day, warm-night, unpaid-helper, and energy-shortfall inputs are winsorised p2/p98 then min-maxed; composite floored at 0.01.
- **Rationale:** data and construct limitations remain, so the state-level specification is provisional; documented user decisions to retain the adaptive-capacity proxy, both labour indicators, and the 25°C sensitivity threshold are recorded in D4, D5 and D7. Alternatives remain preserved in `docs/research/remaining_work.md`.
- **Coverage:** 33 states join (36 climate × 36 labour = 36; 3 — J&K, Ladakh, Andaman — lack state-level CEA electricity and are excluded, not imputed).
- **Validation status:** labour inputs design-based (median RSE 2.4–7.8%); index **locally computed**, not externally validated.
- **Status:** CALCULATED LOCALLY, PROVISIONAL, AND WITHHELD FROM THE DASHBOARD; alternatives (region-level actual shortfall, no-AC E×S, NFHS cooling) remain available for validation/sensitivity work.

## D12. Exposure construction — double-counting finding
- **Finding (2026-11-11):** `outdoor_share` (Exposure) and `unpaid_helper_share`
  (Sensitivity) correlate **r = 0.70** (Spearman 0.74); both are driven by agricultural/
  unpaid-family labour, so the multiplicative E×S form double-counts one underlying
  construct. The provisional AC proxy (1−AC) is near-orthogonal to the composite (ρ=0.036).
- **User decision (2026-11-24):** retain both labour indicators; the correlation is accepted as a documented limitation for this version. No formula is changed by this decision.
- **Recommended alternative re-spec:** Exposure = climate only; Sensitivity = combined
  labour structure (outdoor + unpaid); AC unchanged. Documented in
  `exposure_methodology_report.md`; both specifications retained.
- **Status:** ALTERNATIVE SPECIFICATION retained for sensitivity comparison; the user's decision in D5 is to keep both current indicators. The demonstrated overlap remains a limitation.

## D13. Electricity as an adaptive-capacity proxy — two constructs
- **Finding (2026-11-11):** the state-level CEA CSV (requirement−availability,
  reported 0–25%; actual/anticipated basis unverified) and the region-level PSP (actual energy-not-supplied, 0.04–1.07%) are
  **uncorrelated (ρ=0.142)** — they measure different things, and neither discriminates
  state-level reliability. Reinforces D4: electricity is a weak AC proxy; cooling access
  (NFHS) is the preferred alternative.
- **Status:** documented; AC proxy is retained provisionally under D4. Validation and source provenance remain open.
