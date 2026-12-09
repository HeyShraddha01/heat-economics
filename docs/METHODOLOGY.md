# Methodology

This document describes the research design and the methods that are **implemented** in this
repository. Where a step is planned or deferred, it is marked explicitly. The project reports
**descriptive co-occurrence** — it does not estimate causal effects.

Authoritative sources for decisions and formulas: [`research/decision_log.md`](research/decision_log.md),
[`research/formula_registry.md`](research/formula_registry.md), and
[`research/final_calculation_freeze.md`](research/final_calculation_freeze.md).

## 1. Research question and objectives

The project asks where extreme heat exposure overlaps with women's work in India, and which
states/districts combine high heat exposure, heat-exposed employment, and low adaptive capacity.

Objectives:

1. Map the spatial distribution of heat exposure across Indian states and districts.
2. Describe women's employment structure (outdoor work, unpaid family work) at state level.
3. Integrate climate, labour, and grid/electricity indicators into one provisional index.
4. Produce a reproducible data pipeline and an interactive decision-support dashboard.

## 2. Geographic scope and unit of analysis

- **Primary unit:** district (326 districts have project estimates), with **state-level** analysis
  as the headline unit and NSS-region fallback where the survey design does not support districts.
- The state composite joins **33 states/UTs**. Jammu & Kashmir, Ladakh, and Andaman & Nicobar
  Islands are **excluded** (no state-level CEA electricity series); they are not imputed.
- Map geometry uses geoBoundaries ADM2 2021 (ODbL 1.0). District estimates are published only where
  the PLFS basic stratum is district-level (`bstrm LIKE 'D%'`); elsewhere NSS region or state is used
  (decision D2).

## 3. Data acquisition and processing

Acquisition, cleaning, and source-level provenance are documented in
[`DATA_SOURCES.md`](DATA_SOURCES.md) and [`research/source_inventory.md`](research/source_inventory.md).
In brief, raw inputs are loaded into DuckDB (`data/heat.duckdb`, `data/power_analytics.duckdb`,
`data/mgnrega_analytics.duckdb`), cleaned and transformed by `dbt` models (`clean_*` → `mart_*`),
and the Python reference implementations in `analysis/` mirror the SQL logic.

## 4. Climate-data aggregation

- **Input:** NASA POWER daily temperature and humidity, 2010-01 to 2026-03 (21.6M cell-days over
  3,651 grid cells).
- **Heat index:** NWS heat index from `Tmax` and daily-mean relative humidity. Because the humidity
  term is a daily mean (not the diurnal minimum coincident with `Tmax`), the construction is an
  **upper bound** on heat stress.
- **Heat day:** heat index ≥ 41 °C.
- **Warm night:** `Tmin ≥ 25 °C` — a **fixed sensitivity threshold**, not a climatological anomaly
  or standard percentile-based warm-night index (decision D7; the 1991–2020 IMD baseline is not
  present).
- **Aggregation:** population-weighted (area-weighted cell→state/district using WorldPop 2020;
  centroid assignment was rejected — decision D3). Climate indicators use 2015–2025 means where the
  index specification calls for a climate summary.

## 5. Survey-weighted labour estimation (PLFS 2025)

- **Weighting:** PLFS survey weights `MULT/100`, usual status (`ps+ss`), ratio estimator.
- **Variance:** with-replacement (SRSWR) ratio-MSE with the `NSC` finite-population correction at the
  FSU×SSS level (decision D1).
- **District validity:** district-level estimates are design-valid only where the basic stratum is
  `D` (decision D2).
- The all-India, rural, and urban female LFPR benchmarks reproduce the published 40.0 / 45.9 / 27.7.
  An official state-level RSE comparison (MoSPI Appendix B, Table 1RSE) is **pending** — see
  [`research/source_inventory.md`](research/source_inventory.md).

## 6. Composite vulnerability index (provisional)

The state-level index is a geometric mean of three components (decision D11), floored at 0.01:

```
HVI = max( (E × S × (1 − AC))^(1/3), 0.01 )
```

| Term | Meaning | Construction |
|---|---|---|
| **E** (Exposure) | climate × outdoor-work share | `climate = 0.5·minmax(heat_days) + 0.5·minmax(warm_nights)` (2015–2025); the outdoor-work share is not re-normalised after the product |
| **S** (Sensitivity) | unpaid-family-helper share | `minmax(unpaid_helper_share)` |
| **AC** (Adaptive capacity) | grid-adequacy proxy | `AC = 1 − minmax(energy shortfall %)` from the CEA state CSV (2020–2023), retained as an **explicitly provisional** proxy (decisions D4, D10) |

Normalisation: inputs are winsorised at the 2nd/98th percentiles then min-max scaled (decision D8).
Composite scores, ranks, and 90% rank intervals are published in
`web/public/data/snapshot.json` as **provisional** (`meta.provisional = true`).

**Alternative specifications** (retained for sensitivity comparison):

- **Spec B** — climate-only exposure, combined labour sensitivity:
  `E = 0.5·heat_days_norm + 0.5·warm_nights_norm`, `S = mean(outdoor_share, unpaid_helper_share)`;
  Spearman vs. Spec A = 0.957.
- **No-AC** — omit the adaptive-capacity term: `max((E × S)^(1/2), 0.01)`; Spearman vs. Spec A = 0.825.

**Known construct limitations:** outdoor-work share and unpaid-helper share correlate
(r = 0.70, Spearman 0.74), so the multiplicative E×S form partly double-counts one underlying
labour construct (decision D12). The CEA state shortfall is weakly correlated with regional actual
energy-not-supplied (ρ = 0.142), so electricity is a weak adaptive-capacity proxy (decision D13).

## 7. Robustness and Monte Carlo weighting

- Dirichlet re-weighting over 1,000 draws (seed 0) perturbs the indicator weights.
- Each state's rank distribution is summarised by a **90% rank interval**
  (`rank_lo_90`, `rank_median`, `rank_hi_90`) and `quartile_stability`.
- Under most weight combinations, Jharkhand, Rajasthan, Bihar, and Uttar Pradesh remain in the top
  quartile 94–100% of the time (see [`research/robustness_report.md`](research/robustness_report.md)).
- Statistical rank stability validates the ranking's stability, **not** the validity of the proxy
  constructs.

## 8. Dashboard architecture

- **Routes (Next.js, static export):** `/` (Overview), `/state` (State profile), `/grid` (Heat & grid).
- **Data loading:** `web/lib/data.ts` reads `web/public/data/snapshot.json` (states, claims, grid
  analysis, MGNREGA seasonality) and `district_snapshot.json` (326 districts).
- **Provenance:** every external number is traceable through the provenance dialog
  (`web/lib/sources.ts`) and the claims register.
- The dashboard exposes alternative specifications, 90% rank intervals, and source attributions so
  users can inspect the provisional nature of the index.

## 9. Limitations and future work

- The composite is **provisional and not externally validated**; ranks should not be presented as
  validated conclusions.
- The CEA adaptive-capacity proxy has unconfirmed provenance, units, and actual/anticipated basis.
- The heat index is an upper bound; warm nights use a fixed 25 °C threshold, not a baseline.
- MGNREGA (partial coverage, 30 states/555 districts) and TUS published tables are **descriptive
  context only** and are excluded from the index (decision D6).
- District profile drill-down, district robustness, Snowflake port, and TUS unit-level processing are
  **deferred** (see [`research/implementation_matrix.md`](research/implementation_matrix.md)).

## 10. Implemented vs. planned

**Implemented:** DuckDB + dbt pipeline, synthetic fixtures, NASA POWER climate marts, PLFS survey
estimation, state index + snapshot (v3), district index + map, grid threshold model, MGNREGA
seasonality, robustness analysis, three-route dashboard, CI, claims gate.

**Planned/deferred:** Snowflake port and parity, district drill-down/robustness, official RSE
comparison, IMD 1991–2020 baseline, TUS unit-level processing, Survey of India georeferenced overlay.
