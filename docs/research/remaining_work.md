# Remaining work

Actionable backlog for the **current local submission phase**, updated 2026-11-24. Snowflake migration, cloud parity, and public deployment belong to later phases in [`../../Instructions.md`](../../Instructions.md).

## Before local submission

1. **Local gate:** passed on 2026-11-24; results are recorded in [`implementation_matrix.md`](implementation_matrix.md). The existing Python environment was used; `make setup` was not rerun. Keep generated databases, logs, dependency directories, and PLFS microdata out of Git.
2. **Reconcile project status:** complete. The mentor-provided README and Instructions match the supplied originals; current project status is recorded in the decision log, implementation matrix, thesis outline, this backlog, and `../mentor_handoff.md`.
3. **Review the dashboard once more:** complete on 2026-11-24. The current dashboard was reviewed and approved; its information controls expose assumptions and sources. Refreshed captures are linked from the dated screenshot README.
4. **Review the Git staging set:** stage only intended source, documentation, tests, and approved public assets; do not stage raw/restricted data, local databases, credentials, logs, or generated frontend directories.

## Validation still open

- **CEA state CSV provenance:** establish the exact original file, units, and actual-versus-anticipated basis. Until then, keep the metric explicitly described as a provisional grid-adequacy assumption.
- **PLFS reliability comparison:** official Appendix B RSE tables have not been compared with the computed RSEs.
- **Climate limits:** the 25°C night count remains a fixed sensitivity measure; an IMD 1991–2020 baseline is not present. Tmax paired with daily-mean relative humidity is documented as an upper-bound heat-index construction.
- **Labour-indicator overlap:** both chosen measures remain in the model; correlation and potential extra weighting must remain documented.
- **Geography:** the state-level NWIC boundary resource is not established as the Survey of India OVSF/1M/7 product and its detailed reuse terms remain unclear, so that asset is excluded from Git. The district view uses the separate geoBoundaries 2021 ADM2 data under its recorded ODbL license; its political-boundary overlay against Survey of India has not been formally checked.
- **Coverage:** the state composite contains 33 joined states/UTs; state electricity shortfall is absent for Jammu & Kashmir, Ladakh, and Andaman and Nicobar Islands. Do not impute these silently.

## Later or optional work

- District-level profile drill-down and district robustness remain outside the current dashboard scope; the overview now restores district-map exploration, with values only for joined rows.
- TUS unit-level processing requires the restricted or otherwise unavailable microdata; the published table seeds are not unit-level estimates.
- Snowflake account, migration, parity, and cost checks are deferred until the local gate is green.
- Policy brief and thesis findings should use only results whose source, calculation, and reliability status are documented.

## Settled choices for this version

| Decision | Current choice | Record |
|---|---|---|
| Adaptive capacity | Keep CEA normalized shortfall as a provisional grid-adequacy proxy, with inverse direction in vulnerability. | [`decision_log.md` D4, D10](decision_log.md) |
| Labour measures | Keep outdoor-work share and unpaid-helper share as separate indicators; retain overlap caveat. | [`decision_log.md` D5, D12](decision_log.md) |
| Warm-night measure | Keep `Tmin ≥ 25°C` as a fixed sensitivity threshold, not a local anomaly definition. | [`decision_log.md` D7](decision_log.md) |
| MGNREGA | Descriptive analysis only; exclude from the composite. | [`decision_log.md` D6](decision_log.md) |
