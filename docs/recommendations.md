# Project decisions and recommendations

This document is a short guide to the current approved choices. It replaces the earlier version that treated these choices as awaiting approval. Full evidence, alternatives and limitations remain in the linked research records.

## Current choices

| Topic | Current choice | Remaining limitation | Detail |
|---|---|---|---|
| Adaptive capacity | Retain normalized CEA state energy shortfall as a provisional grid-adequacy proxy. Higher shortfall means lower proxy capacity. | The local CSV’s exact provenance, units, and actual-versus-anticipated basis are unconfirmed; it does not measure household cooling access. | [`research/decision_log.md` D4, D10](research/decision_log.md); [`indicator decisions and sources`](research/indicator_decisions_and_sources_2026-11-24.md) |
| Women’s work | Retain outdoor-work share and unpaid-helper share as separate indicators. | They are correlated (Pearson r = 0.70; Spearman ρ = 0.74), so related work patterns may receive additional weight. | [`research/decision_log.md` D5, D12](research/decision_log.md); [`exposure methodology`](research/exposure_methodology_report.md) |
| Warm nights | Retain `Tmin ≥ 25°C` as a fixed sensitivity count. | It is not a local climatological anomaly or a universal health threshold; the IMD baseline is not present. | [`research/decision_log.md` D7](research/decision_log.md); [`indicator decisions and sources`](research/indicator_decisions_and_sources_2026-11-24.md) |
| MGNREGA | Keep programme person-days descriptive; exclude them from the composite. | Current source coverage is partial and values include cumulative snapshots. | [`research/decision_log.md` D6](research/decision_log.md); [`MGNREGA guide`](MGNREGA_FY2025_26_guide.md) |
| Map geometry | The supplied NWIC resource metadata attributes the state-boundary source to SOI; do not call it the OVSF/1M/7 product. | Formal political-map alignment and redistribution rights remain unverified. | [`geographic coverage and source notes`](research/geographic_coverage_report.md) |

## Interpretation advice

Describe the index as a **provisional state-level co-occurrence measure**. It does not establish that heat caused a labour, health, income, or care outcome. The input periods differ: climate 2015–2025, PLFS 2025, and the CEA state CSV 2020–2023. Do not describe the CEA proxy as household electricity reliability, affordability, appliance ownership, or cooling access.

Keep the dashboard concise. Show only available values and short metric definitions; put source links, assumptions, and fuller limitations behind the information controls and in the documentation.

## Open validation work

The decisions above are settled for this version; the following evidence gaps are not:

1. Authenticate the local CEA CSV’s source file, units, and actual-versus-anticipated definition, or continue to label it explicitly as an assumption.
2. Compare PLFS state/district reliability estimates with the official Appendix B RSE tables if those tables can be obtained.
3. Preserve the 25°C threshold label unless a locally defined climatological baseline is acquired and computed.
4. Complete the local build, pipeline, and frontend checks listed in [`../Instructions.md`](../Instructions.md) before beginning the Snowflake phase.
