# Mentor handoff — local project snapshot

Updated 2026-11-24. This note records the decisions and work completed for the local-first project handoff. The mentor-provided `README.md` and `Instructions.md` are retained unchanged; this is the current status supplement.

## What is included in the project ZIP

- Application, pipeline, tests, source documentation, and the latest dashboard screenshots.
- `data/fixtures/`: generated synthetic PLFS-shaped person and household records, planted truth, and fixture metadata. These records are artificial and are safe to share; they are used by the local build.
- Tracked, non-microdata published benchmark seeds and the already-reviewed aggregate dashboard snapshots under `dbt/seeds/` and `web/public/data/`.
- The dashboard's district geometry and its in-repository source/license notices.

## What is deliberately excluded

- Official PLFS person/household microdata and Time Use Survey unit records. Their raw files are restricted or have redistribution terms that do not permit bundling. The three local-data validation tests therefore remain opt-in and cannot be run from this handoff ZIP.
- Local DuckDB databases, raw NASA/WorldPop/CEA downloads, external boundary downloads, credentials, virtual environments, dependency folders, build outputs, and machine-specific files. The synthetic DuckDB is reproducible with `make build`.
- Snowflake credentials, account setup, cloud migration, and deployment artifacts; that phase is deferred.

No private unit-level data is required for the synthetic pipeline demonstration.

## Decisions settled for this version

- **PLFS weight:** use `MULT / 100` as the final person weight. The benchmark point estimates have been reproduced; the direct design-based RSE comparison with MoSPI Appendix B remains open.
- **Heat:** retain `Tmin >= 25°C` as a fixed warm-night sensitivity threshold, not as a local climatological anomaly. Tmax paired with daily-mean RH is described as an upper-bound heat-index construction.
- **Labour indicators:** retain outdoor-work share and unpaid-helper share separately, while documenting potential overlap and extra weighting.
- **Adaptive capacity:** retain normalized CEA electricity shortfall as a provisional grid-adequacy proxy, inverse in the vulnerability construction. CEA source provenance, units, and actual/anticipated basis still need confirmation.
- **MGNREGA:** keep descriptive and outside the composite.
- **Interpretation:** all findings are descriptive; the composite is provisional and no state rank is presented as validated.
- **Geography:** Jammu & Kashmir is shown as one grey region in the dashboard. The district layer is from the recorded geoBoundaries source; a formal overlay against the Survey of India map has not been completed.

The fuller rationale and citations are in `docs/research/decision_log.md`, `docs/research/indicator_decisions_and_sources_2026-11-24.md`, and the source/evidence registers.

## Work completed and current checks

- Local synthetic build: dbt 76/76 nodes passed.
- Slow test suite: 113 passed, 3 skipped. The skips are opt-in local validations requiring excluded PLFS/NASA source data.
- Python lint, SQL transpilation check (56 models), frontend lint, and frontend production build passed locally.
- PLFS benchmark point estimates: all-India female LFPR 40.016962% vs published 40.0%; rural 45.879% vs 45.9%; urban 27.671% vs 27.7%. These reproduce the published rounded values. Appendix B RSE comparison remains outstanding.
- Latest dashboard captures were refreshed on 2026-11-24 for all three views and the provenance dialog, in both themes at desktop, tablet, and phone widths. See `docs/research/screenshots/2026-11-24/README.md`.
- GitHub CI completed successfully after the dependency fix; the current local `main` and `origin/main` were aligned at the last check. This ZIP is a local evaluation copy, not a Git commit.

## Remaining validation and later work

1. Compare calculated PLFS design-based RSEs with MoSPI Appendix B and record the result.
2. Confirm the source file, units, and actual-versus-anticipated basis for the CEA state CSV.
3. Complete the documented climate and labour-indicator sensitivity checks; add an IMD 1991–2020 baseline only if the research scope calls for it.
4. Formally check the district political boundary overlay against Survey of India reference material and clarify reuse terms before replacing or redistributing boundary data.
5. Keep missing state electricity-shortfall coverage visible; do not silently impute Jammu & Kashmir, Ladakh, or Andaman and Nicobar Islands.
6. Snowflake migration/parity, public deployment, policy brief, and thesis completion are later-phase work.

The detailed live backlog is `docs/research/remaining_work.md`; the implementation matrix and evidence register distinguish implemented work from open validation.

## Rebuild the demo locally

```sh
make setup
make build
make test
make test-slow
make transpile-check
cd web && npm ci && npm run lint && npm run build
```

The pipeline demo uses the included synthetic fixtures. The local microdata validations require separately authorized source files and are not part of this ZIP.
