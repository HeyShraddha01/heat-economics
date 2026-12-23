# Remaining work

Actionable backlog for the **current local submission phase**, updated 2026-12-07. Snowflake migration, cloud parity, and public deployment belong to later phases in [`../../Instructions.md`](../../Instructions.md).

## Before local submission

1. **Local gate:** on 2026-12-23 the Python 3.11 environment was restored from the declared project dependencies. `make grid-build`, `make mgnrega-seasonality`, the safe `make snapshot-refresh`, `make manifest`, and `make check-claims` passed. The raw `make snapshot` path was deliberately not run because it can process restricted PLFS files. `make test-slow` passed (128 passed, 4 skipped); Python lint and SQL transpilation passed. Frontend snapshot test/build passed; frontend lint exited successfully with 1,135 warnings and no errors. The manifest generator excludes the restricted PLFS path without checking or reading it. Keep generated databases, logs, dependency directories, and PLFS microdata out of Git.
2. **Reconcile project status:** complete. The mentor-provided README and Instructions match the supplied originals; current project status is recorded in the decision log, implementation matrix, thesis outline, this backlog, and `../mentor_handoff.md`.
3. **Review the dashboard once more:** complete on 2026-11-24. The current dashboard was reviewed and approved; its information controls expose assumptions and sources. Refreshed captures are linked from the dated screenshot README.
4. **Review the Git staging set:** stage only intended source, documentation, tests, and approved public assets; do not stage raw/restricted data, local databases, credentials, logs, or generated frontend directories.

## Validation still open

- **CEA state CSV provenance:** recovered the matching historical CEA API schema from a 2025-03-20 Wayback capture; all 1,579 local rows match the archived requirement/availability pair to 0.01 MU after entity-name/merger reconciliation. CEA monthly PSP reports establish MU net and `Energy Supplied`, but the API/report vintage and conflicting duplicate rows lack an authoritative selection rule or field dictionary. Keep the series and proxy explicitly provisional pending that definition. See [`electricity_validation_report.md`](electricity_validation_report.md).
- **PLFS reliability comparison:** downloaded the official MoSPI Annual Report 2025 Appendix B [Table (1RSE) workbook](https://www.mospi.gov.in/uploads/documents/publicationsReports/APPENDIX-B/Table%20(1RSE).xlsx) to ignored raw storage on 2026-12-07. It has rural, urban and rural+urban sections for female LFPR in usual status (ps+ss), age 15+. Official all-India female LFPR RSEs are 0.45%, 0.68%, and 0.38%, respectively. The local `data/heat.duckdb` mart currently contains only state codes `01` and `02` for this measure, so it cannot support a state-by-state comparison. Do not recompute from restricted unit records. To finish, provide a CSV export from the final `mart_plfs_estimates_2025` for `geo_level='state'`, `indicator='lfpr'`, `basis='ps_ss'`, female, with `geo_id`, `sector_grp`, `estimate`, `se`, and `rse`; no unit-level data is needed. See [`PLFS workbook details`](source_inventory.md).
- **Climate limits:** the 25°C night count remains a fixed sensitivity measure; an IMD 1991–2020 baseline is not present. Tmax paired with daily-mean relative humidity is documented as an upper-bound heat-index construction.
- **Labour-indicator overlap:** both chosen measures remain in the model; correlation and potential extra weighting must remain documented.
- **Geography:** NWIC-derived geometry is excluded from project assets until its OVSF/1M/7 provenance and reuse terms are confirmed. Both state and district map layers use geoBoundaries ADM2 2021 geometry under recorded ODbL attribution. The official Survey of India 1:4M English Political Map, 13th Edition/2026, was downloaded and visually inspected, but a georeferenced geometry overlay was not completed; the exact reference file and link are recorded in [`geographic_coverage_report.md`](geographic_coverage_report.md).
- **Coverage:** the state composite contains 33 joined states/UTs; state electricity shortfall is absent for Jammu & Kashmir, Ladakh, and Andaman and Nicobar Islands. Do not impute these silently.

## Later or optional work

- District map exploration remains in scope and is implemented with the geoBoundaries ADM2 2021 geometry under ODbL attribution. District profile drill-down and district robustness remain outside scope. The political-boundary overlay against Survey of India remains an open check. NWIC-derived geometry remains excluded until reuse terms are confirmed.
- TUS unit-level processing requires the restricted or otherwise unavailable microdata; the published table seeds are not unit-level estimates.
- Snowflake account, migration, parity, and cost checks are deferred until the local gate is green.
- Policy brief and thesis findings should use only results whose source, calculation, and reliability status are documented. Composite ranks remain provisional and must not be presented as validated findings.

## Settled choices for this version

| Decision | Current choice | Record |
|---|---|---|
| Adaptive capacity | Keep CEA normalized shortfall as a provisional grid-adequacy proxy, with inverse direction in vulnerability. | [`decision_log.md` D4, D10](decision_log.md) |
| Labour measures | Keep outdoor-work share and unpaid-helper share as separate indicators; retain overlap caveat. | [`decision_log.md` D5, D12](decision_log.md) |
| Warm-night measure | Keep `Tmin ≥ 25°C` as a fixed sensitivity threshold, not a local anomaly definition. | [`decision_log.md` D7](decision_log.md) |
| MGNREGA | Descriptive analysis only; exclude from the composite. | [`decision_log.md` D6](decision_log.md) |
