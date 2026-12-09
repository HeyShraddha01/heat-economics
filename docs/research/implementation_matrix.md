# Implementation matrix

Current workstream summary, updated 2026-12-07. It describes the local project and separates implemented work from validation still open. The Snowflake phase is deferred. Use the current decision log, formula registry and source inventory for active status.

| Workstream | Status | Evidence and remaining limit |
|---|---|---|
| Climate acquisition and processing | Implemented locally | NASA POWER acquisition and state/district climate marts are documented in the source inventory and work log. Heat days use Tmax with daily-mean RH and are treated as an upper-bound construction; 25°C nights are a sensitivity count. |
| Geography and population weights | Partially complete | State weights and district climate processing exist. District map exploration is in scope and uses geoBoundaries ADM2 2021 geometry with ODbL attribution. District profile drill-down and district robustness are out of scope. PLFS/LGD/NREGA crosswalk coverage and northern/source geometry limits remain documented. Survey of India’s 2026 1:4M map was obtained and visually inspected; georeferenced overlay remains open. NWIC-derived geometry is excluded pending reuse terms. |
| Power data | Partially complete | CEA/Grid-India source tables and extraction reports exist. The 2025-03-20 archived CEA API capture matches all 1,579 local state CSV field pairs to 0.01 MU after entity merger/name reconciliation. CEA monthly PSP reports support MU net and Energy Supplied; duplicate conflicts and revision selection remain unresolved. Keep normalized shortfall explicitly provisional. |
| PLFS labour estimates | Implemented with validation gap | The 2025 all-India, rural, and urban LFPR benchmarks reproduce within published rounding. Official Annual Report 2025 Table (1RSE) workbook downloaded; all-India female LFPR RSEs for age 15+ usual status are 0.45% rural, 0.68% urban, and 0.38% rural+urban. State-level project comparison awaits an aggregate mart export; no restricted unit file was accessed. The state work indicators retain their documented overlap. |
| MGNREGA and TUS | Partial/descriptive | MGNREGA has a documented partial-coverage district-month pipeline and remains outside the composite. Published TUS table seeds are present; no unit-level TUS processing is claimed. |
| Provisional index | Implemented, not externally validated | The current specification is documented in the decision log and formula registry. The state composite contains 33 joined units. CEA adaptive-capacity proxy, different input periods, and labour-indicator correlation constrain interpretation. |
| Robustness | Partial | The state robustness report exists. District robustness and additional source/specification sensitivity work remain optional validation tasks; statistical rank stability does not validate the proxy constructs. |
| Dashboard | Implemented locally; current UI reviewed | Three routes and provenance controls are present. The overview map switches between state and district layers using geoBoundaries-derived ODbL geometry. There are 734 named district polygons; Jammu & Kashmir is rendered as one grey region, leaving 714 individually displayed districts, of which 326 have project estimates. The screenshot set was refreshed on 2026-11-24 for Overview, State profile, Heat & grid, and provenance dialog in light/dark themes at desktop, tablet, and phone widths; see the dated screenshot README. The user reviewed the current dashboard and approved its presentation. |
| Local build and delivery checks | Passed locally on 2026-11-24 | dbt build 76/76; full `make test-slow` run 113 passed, 3 skipped; Python lint, SQL compilation/transpilation, frontend build and frontend lint passed. `make web-dev` could not bind in the restricted environment. |
| Snowflake and public deployment | Deferred | No Snowflake parity or cloud deployment is claimed in this local phase. Begin only after local checks are green and the later phase starts. |
| Thesis and policy brief | In progress | The thesis empirical findings section remains partly open. Report only reproducible project outputs with limitations; do not present provisional index rankings as validated conclusions. Policy brief should use verified LFPR/TUS claims and explicitly qualify any index references. |

## Current decisions (not awaiting approval)

- **D4/D10:** retain the normalized shortfall from the local CEA mirror only as a provisional grid-adequacy proxy; original source, units and actual/anticipated basis remain open.
- **D5/D12:** retain both outdoor-work and unpaid-helper indicators; acknowledge their correlation and possible extra weighting.
- **D7:** retain `Tmin ≥ 25°C` as a fixed sensitivity threshold; it is not a local climatological anomaly.
- **D6:** keep MGNREGA descriptive and outside the index.
- **Map:** NWIC metadata attributes the supplied state-boundary resource to SOI, but it is not verified as OVSF/1M/7; see [`geographic_coverage_report.md`](geographic_coverage_report.md). Redistribution terms remain open.

For detailed actions, see [`remaining_work.md`](remaining_work.md). For source rationale, see [`indicator_decisions_and_sources_2026-11-24.md`](indicator_decisions_and_sources_2026-11-24.md).
