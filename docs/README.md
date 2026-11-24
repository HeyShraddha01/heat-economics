# Project documentation guide

Use this page to find the current instruction, decision, evidence, or project-status record. The mentor-provided root README and Instructions are preserved unchanged. The root README is the original project brief: its introduction lists MGNREGA and TUS among intended index inputs, while current decision D6 keeps MGNREGA descriptive-only and TUS published-table context outside the composite. Current implementation status is in the matrix below. Older redundant handoff audits are not the active project record; current decisions and validations are summarized in the documents below.

## Start here

| Need | Document |
|---|---|
| Build phases, gates, data-safety rules | [`../Instructions.md`](../Instructions.md) |
| Quick start and repository map | [`../README.md`](../README.md) |
| Current decisions and approval status | [`research/decision_log.md`](research/decision_log.md) |
| Current workstream status | [`research/implementation_matrix.md`](research/implementation_matrix.md) |
| Actionable remaining local work | [`research/remaining_work.md`](research/remaining_work.md) |

## Data and methods

| Topic | Document |
|---|---|
| Data sources and collection status | [`research/source_inventory.md`](research/source_inventory.md) |
| Field meanings and table notes | [`data_dictionary.md`](data_dictionary.md), [`README_data_notes.md`](README_data_notes.md) |
| Data contracts | [`contracts/`](contracts/) |
| Formula definitions | [`research/formula_registry.md`](research/formula_registry.md), [`research/final_calculation_freeze.md`](research/final_calculation_freeze.md) |
| Current index choices and literature | [`research/indicator_decisions_and_sources_2026-11-24.md`](research/indicator_decisions_and_sources_2026-11-24.md) |
| Claims and their verification state | [`claims_register.csv`](claims_register.csv), [`research/evidence_register.csv`](research/evidence_register.csv) |
| PLFS methods and remaining benchmark checks | [`research/formula_registry.md`](research/formula_registry.md), [`adr/0001-phase0-spikes.md`](adr/0001-phase0-spikes.md) |
| Geographic source, conversion and rights status | [`research/geographic_coverage_report.md`](research/geographic_coverage_report.md) |

## Dashboard review

- Last screenshot set (needs recapture after final UI edits): [`research/screenshots/2026-11-24/README.md`](research/screenshots/2026-11-24/README.md)
- Previous responsive/layout scan (needs rerun after final UI edits): [`research/dashboard_layout_audit_2026-11-24.md`](research/dashboard_layout_audit_2026-11-24.md)
- UI requirements: [`ui_design_directives.md`](ui_design_directives.md)

## Deliverables and logs

- Thesis outline: [`thesis_outline.md`](thesis_outline.md)
- Policy recommendations: [`recommendations.md`](recommendations.md)
- MGNREGA data guide: [`MGNREGA_FY2025_26_guide.md`](MGNREGA_FY2025_26_guide.md)
- Work history: [`research/work_log.md`](research/work_log.md)
- Screenshot captures describe the local working tree at capture time; they are not production screenshots.

## Commit safety

The mentor's root instructions include `git add .` for the initial scaffold and also require checking status and the staged diff before each commit. This working tree's `.gitignore` excludes PLFS data, local databases, credentials, caches, deferred Snowflake work, machine-specific audit helpers, stale screenshots, and the NWIC-derived state GeoJSON whose redistribution terms are unconfirmed. The separate district-map GeoJSON is derived from the geoBoundaries source under ODbL; its notice is in `web/public/data/BOUNDARIES_NOTICE.md`. Review the staged diff before committing.
