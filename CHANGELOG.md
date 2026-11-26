# Changelog

## 2026-11-25

### Data, Pipelines & Governance
- `tools/refresh_snapshot.py`: Computes v3 `snapshot.json` with Spec A/B/No-AC composites, 1,000-draw Dirichlet rank intervals, claims, and optional DuckDB marts.
- `tools/build_state_index.py`: Emits provisional composite/ranks via `enrich_state_records` and preserves optional `lfpr_cws`.
- `web/public/data/snapshot.json`: Upgraded to v3 with provisional scores, 90% rank intervals, sensitivity specs, 17 claims, and grid/MGNREGA status blocks.
- `analysis/state_estimates.py`: Added state-level Current Weekly Status (`lfpr_cws`) estimation with SRSWR design-based SEs.
- `analysis/mgnrega_seasonality.py` & `tools/build_mgnrega_seasonality.py`: Added Apr–Jun vs. Jan–Mar MGNREGA women's share/person-days comparison with bootstrap 95% CIs (`mart.mgnrega_heat_seasonality`).
- `tools/build_grid_analysis.py`: Added DuckDB builder fitting piecewise temperature–demand hinge models (`mart.grid_demand_threshold`) with regional fallback.
- `tools/build_manifest.py` & `docs/data_manifest.json`: Added SHA-256 and byte-size manifest for tracked assets plus raw-input provenance policies.
- `docs/claims_register.csv`: Verified active brief/index/validation claims against primary sources and retired stale/unverifiable entries (`C010`, `C012`).
- `tools/check_claims_and_copy.py`: Added CI gate checking verified brief/index claims, snapshot claim parity, and non-causal UI copy.
- `tests/unit/test_*.py`: Added/extended unit tests for snapshot enrichment, state CWS, MGNREGA seasonality, grid hinge fitting, manifest, and claims gate.
- `docs/research/indicator_decisions_and_sources_2026-11-24.md` & `exposure_methodology_report.md`: Reconciled geoBoundaries map source note and post-fix no-AC Spearman reference.

### Editorial UI, Motion & Visual System
- `web/public/images/india-heat-work-editorial.jpg` & `web/components/HeatWorkArtwork.tsx`: Added full-bleed painterly Indian summer-heat artwork seamlessly masked into the hero canvas.
- `web/app/globals.css`: Rebuilt visual theme with Fraunces serif display typography, warm alabaster/obsidian surfaces, geru terracotta accent, multi-edge hero `mask-image` blend, and native CSS scroll-driven progress bar.
- `web/components/MotionPrimitives.tsx` & `web/app/layout.tsx`: Added `motion/react` (`MotionConfig reducedMotion="user"`), shared `layoutId` pills, compositor-only `scaleX`/`scaleY` meters, and `AnimatePresence` state transitions.
- `web/components/Nav.tsx`: Added scroll progress bar, minimal terracotta horizon emblem, and `layoutId` active tab indicator.
- `web/components/StoryScrollytelling.tsx`: Added 4-chapter sticky scrollytelling with interactive scatter plots (floating hover cards + dot spotlight), Top-8 rank-interval chart, and TUS/grid contrast view.
- `web/app/page.tsx`: Redesigned Overview into a 5-act editorial feature (blended masthead, 4 headline stat columns, scrollytelling, interactive atlas, progressive-disclosure methodology drawer).
- `web/components/HeatMap.tsx` & `DistrictMap.tsx`: Harmonized natural-dye choropleth ramp, added provisional rank tooltips, and added reactive selected-state polygon halo + outline layers.
- `web/components/StateExplorer.tsx`: Added provisional composite default, plain-English sensitivity toggle, FLIP rank-reordering rows, top-quartile marker (`#1–#8`), and `E·S·AC` hover breakdowns.
- `web/components/charts.tsx`: Upgraded `TrendChart` (11-yr avg, OLS trendline/slope, animated `pathLength`, night-indigo palette) and added shared-axis `DualHeatChart`.
- `web/lib/data.ts`: Added v3 TypeScript schema, `describeState()`, `buildStateStory()` (33-state median deltas, stability verdict, contrasting peers), and trend helpers.
- `web/app/state/page.tsx`: Added breadcrumb, heat-tinted header, 2-beat state dossier narrative, 1-click contrasting-state chips, visual score equation strip, and `DualHeatChart` toggle.
- `web/app/grid/page.tsx` & `web/components/GridThresholdChart.tsx`: Added 3-beat overnight-heat & grid explainer strip, clickable warm-night peak states, `DualHeatChart` default, 33-state CEA adequacy bar strip, and threshold scatter/reconciliation panel.
- `web/components/ClaimChip.tsx` & `web/components/ResearchSources.tsx`: Added clickable claim chips and live Claims Register tab inside the Data Provenance dialog.

### Build, Tests & Release Readiness
- `web/next.config.mjs`: Enabled `output: "export"` and `images.unoptimized` for static deployment to `web/out/`.
- `web/scripts/verify_snapshot.mjs` & `web/package.json`: Added zero-dependency Node snapshot/district contract test (`npm run test`) and installed `motion`.
- `.github/workflows/ci.yml`: Added `make check-claims` to Python CI and a `web` CI job verifying lint, contract tests, and static export output.
- `Makefile`: Added `snapshot`, `snapshot-refresh`, `grid-build`, `mgnrega-seasonality`, `manifest`, `check-claims`, and `web-test` targets.
- `LICENSE`: Added MIT code license with ODbL boundary attribution and restricted microdata notice.
- `TODO.md`: Added launch, deployment, Zenodo/Ideas for India/IDR publishing, LinkedIn social rollout, and Phase 2/3 checklist.
- `docs/brief/policy_brief.md` & `docs/brief/policy_brief.html`: Created 2-page policy brief (Markdown + print-ready A4 HTML-to-PDF) grounded strictly in verified claims and v3 snapshot figures.
