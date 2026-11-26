# Exposure methodology report

Investigation of why Exposure dominates the provisional index ranking, and whether the
climate × outdoor-work construction is defensible.

> **Decision update (2026-11-24):** the user chose to retain both the outdoor-work and unpaid-helper indicators in the current model. The alternative below remains a sensitivity specification, not a pending approval request or replacement of the current formula. See [`decision_log.md` D5/D12](decision_log.md).

## Empirical findings (33-state index, Spearman vs composite)

| Component | std | Spearman vs composite |
|---|---|---|
| Exposure `E = climate × outdoor_share` | 0.172 | **0.813** |
| Sensitivity `S = unpaid_helper_share` | 0.283 | 0.521 |
| `1 − AC` (energy shortfall) | 0.225 | 0.036 |

## Why Exposure dominates

1. **`outdoor_share` spans a 100× range** (0.8% → 83.9%), so `E = climate × outdoor_share`
   has the widest log-space range and the most rank leverage inside the geometric mean.
2. **The provisional AC proxy is nearly orthogonal to the ranking** (ρ = 0.036): dropping
   it leaves rankings largely stable (no-AC Spearman ρ = 0.806 after the AC directionality
   fix in `robustness_report.md`; earlier pre-fix run was 0.888). The ranking is primarily
   driven by E and S, and E carries more signal than S.
3. Climate and outdoor_share are weakly **negatively** correlated (r = −0.20), so the
   product does not double up on a single hot+outdoor signal — the wide E range comes
   from outdoor_share's own spread.

## Double-counting (the substantive problem)

`outdoor_share` (Exposure) and `unpaid_helper_share` (Sensitivity) are **highly
correlated: r = 0.70 (Spearman 0.74)**. Both are driven by the same underlying
construct — agricultural / unpaid-family labour — because unpaid family helpers are
disproportionately in agriculture and construction. The two dimensions therefore
double-count one labour-structure signal, inflating the index's dependence on
agricultural unpaid work and understating independent climate exposure.

## Alternatives compared

| Spec | Exposure | Sensitivity | note |
|---|---|---|---|
| current (multiplicative) | climate × outdoor_share | unpaid_helper_share | double-counts |
| additive exposure | 0.5·climate + 0.5·outdoor_share | unpaid_helper_share | Spearman vs current E = 0.902 (close) |
| **climate-only exposure (recommended)** | climate | outdoor + unpaid (combined labour structure) | removes double-count; outdoor becomes a sensitivity variable |

## Recommendation (provisional)

Move `outdoor_share` out of Exposure and into Sensitivity, so:

- Exposure = climate only (heat days + warm nights) — a purer heat-hazard measure;
- Sensitivity = a labour-structure composite of `outdoor_share` and `unpaid_helper_share`
  (their r = 0.70 justifies combining, not multiplying across dimensions);
- Adaptive capacity = unchanged provisional proxy.

This is a **provisional re-specification** of the working index (D11); it does not
resolve the D5 outdoor-work placement decision, but it eliminates the demonstrated
double-count and makes the theoretical split (exposure = hazard, sensitivity =
occupational structure) explicit. The current and alternative rankings are both
retained; see `robustness_report.md` for the comparison.

### Decision for this version (2026-11-24)

The user chose to retain both outdoor-work share and unpaid-helper share despite their
observed correlation. The project does not change the frozen formula as part of that
decision. The correlation and potential repeated representation of related labour
structure remain a documented limitation. The recommended climate-only/combined-labour
specification above is retained as an alternative for later sensitivity work, not silently
substituted. Supporting source rationale is in
[`indicator_decisions_and_sources_2026-11-24.md`](indicator_decisions_and_sources_2026-11-24.md).

## Theoretical note

In the IPCC AR5/AR6 framing, Exposure is the presence of people in the hazard zone
(occupational *location*), while Sensitivity is the degree of harm given exposure
(occupational *structure/security*). Treating outdoor-work share as Exposure is
defensible under "location", but its 0.70 correlation with unpaid-family labour — a
sensitivity/adaptive-capacity construct — shows the two are not separable in this data,
so the multiplicative E×S form over-weights one underlying variable.
