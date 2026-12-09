# Where Heat Meets Women's Work

**A Research Brief on Heat, Work and Women's Time Use in India**

*Local research edition · 7 December 2026*
*Author: [Author Name] · Interactive atlas: [Live dashboard URL] · Project code and data manifest: repository (not yet publicly released)*

> **Key takeaway:** Official PLFS 2025 benchmarks put female labour-force participation at 40.0% for women aged 15 and over, with 45.9% in rural areas and 27.7% in urban areas. The project reproduces these published values within rounding. MoSPI's 2024 Time Use Survey reports 289 minutes per day of unpaid domestic services for female participants aged 6+ versus 88 minutes for male participants. The project combines these verified context measures with mapped heat and work indicators to support exploration; its composite index remains provisional and is not a validated vulnerability ranking.

## 1. Why this matters

Heat planning often focuses on acute illness and mortality. Women's work also includes agriculture, construction, household production and unpaid family work, while unpaid domestic services continue at home. Describing these conditions together can help planners ask where heat information and work protections should be examined more closely. This brief reports descriptive evidence and does not estimate causal effects.

The official PLFS Annual Report 2025 reports female LFPR (usual status, age 15+) of **40.0% nationally**, **45.9% in rural areas**, and **27.7% in urban areas**. The project's weighted estimates are 40.017%, 45.879%, and 27.671%, respectively, matching those published figures at their reported precision. Computation uses the documented PLFS weights and an SRSWR/NSC ratio-MSE variance method; the latter still needs comparison against MoSPI's Appendix B RSE tables.

MoSPI's Time Use Survey 2024 reports that women aged 6+ who participated in unpaid domestic services spent an average **289 minutes per day**, compared with **88 minutes** for male participants. These are participant averages, not averages across all women and men. This difference describes time use; it does not by itself measure the effect of heat or the availability of rest.

## 2. What the project maps

The local pipeline brings together NASA POWER daily meteorology (2015–2025 summaries), PLFS 2025 labour estimates, CEA/Grid-India power records, published TUS tables, and district geography. The overview supports state and district map exploration. District profiles and district robustness analysis are outside the current scope.

The maps use geoBoundaries India ADM2 2021 geometry under ODbL 1.0 attribution. Their political-boundary overlay against Survey of India remains to be formally checked. NWIC-derived geometry is excluded while its specific reuse terms remain unresolved.

The map measures heat days using the NWS Heat Index with daily maximum temperature and daily-mean relative humidity. This pairing is an upper-bound daytime construction. The count of nights with `Tmin ≥ 25°C` is a fixed sensitivity threshold, not a local climate anomaly: the IMD 1991–2020 baseline is not available in this project. MGNREGA is used descriptively and is not part of the composite index. TUS values come from published tables; no unit-level TUS estimates are claimed.

## 3. Findings supported by the current outputs

| Finding | Evidence | What it does and does not show |
|---|---|---|
| PLFS 2025 point estimates reproduce published LFPR benchmarks | Female LFPR 15+ usual status: 40.017% all-India, 45.879% rural, 27.671% urban; MoSPI reports 40.0%, 45.9%, 27.7% | Confirms point-estimate reproduction within rounding; does not validate all state estimates or the project's variance method. |
| Women's participant average for unpaid domestic services is higher | TUS 2024: 289 minutes/day for female participants aged 6+ versus 88 for male participants | A published time-use difference; it does not establish a heat effect or overnight recovery outcome. |
| The two project labour indicators overlap | Across 33 joined states, outdoor-work share and unpaid-family-helper share correlate at Pearson `r = 0.70`, Spearman `ρ = 0.74` | The indicators capture related labour structure and may give it repeated weight in the provisional specification. Correlation is not causation. |

The project also calculates a provisional 33-state composite and reports rank sensitivity under 1,000 alternative weight draws. Those results depend on the chosen indicators and a CEA state CSV whose source, units, and actual-versus-anticipated basis are unconfirmed. **They are not validated rankings and are not presented here as confirmed state vulnerability findings.**

## 4. Implications for heat-action planning

1. Track occupational context alongside temperature: distinguish outdoor work, unpaid family work, and household domestic work in local assessments.
2. Review worksite protections with workers and local agencies, including shade, drinking water, rest breaks, and heat-aware scheduling.
3. Include overnight temperature conditions in local risk communication while clearly distinguishing fixed thresholds from climatological anomalies.
4. Improve evidence on household cooling access, electricity service, and affordability before treating grid-level supply measures as household adaptive capacity.
5. Use the district map to explore joined estimates and data coverage. Treat missing or unmatched areas as unknown rather than assigning zero risk.

These are planning questions and options, not interventions evaluated by this project.

## 5. Limitations and open checks

- **CEA power proxy:** the local mirror CSV has no original CEA report citation, unit label, or definition of actual versus scheduled/anticipated quantities. The series remains a provisional grid-adequacy proxy only; the exact primary table and its definitions are needed before it can support a verified claim.
- **PLFS reliability:** point estimates reproduce the official benchmark values, but MoSPI Appendix B RSE Excel workbooks were not present in the local files. The official 2025 report lists linked RSE tables; direct comparison is pending the relevant workbook, particularly Table 1RSE for LFPR.
- **Climate baseline:** no IMD 1991–2020 daily baseline is available. `Tmin ≥ 25°C` is a sensitivity count, not a local anomaly measure.
- **Survey scope:** PLFS estimates use the documented SRSWR/NSC approximation and need external RSE comparison. Restricted PLFS person and household microdata are never included in deliverables. Published TUS tables are used; unit-level TUS processing is not claimed.
- **Geography:** geoBoundaries ADM2 2021 geometry is used with ODbL attribution. The Survey of India overlay check remains open; NWIC-derived geometry is excluded pending reuse terms.
- **Index status:** the composite and its rank stability are conditional on provisional constructs; statistical stability does not validate those constructs.
- **Causality:** the analysis is descriptive. It does not identify effects of heat on health, employment, wages, or time use.

## 6. Sources and reproducibility

- MoSPI, *Annual Report, Periodic Labour Force Survey 2025* (`C001`, `C002`, `C005`); Appendix B lists linked Excel RSE tables.
- MoSPI, *Time Use Survey 2024*, Statements 6.1 and 7.1 (`C007`, `C011`).
- Project calculations and limitations: `docs/research/decision_log.md`, `docs/research/electricity_validation_report.md`, `docs/research/robustness_report.md`, and `docs/data_manifest.json`.
- The reproducibility manifest describes approved project artifacts and public-source inputs; restricted unit-level PLFS microdata are excluded from the archive.

---

**Author:** [Author Name]
**Live dashboard:** [Live dashboard URL]
**Project status:** Local research edition; public deployment and release are deferred.
