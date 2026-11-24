# One-shot build prompt: "Where Heat Meets Women's Work"

> **Historical build prompt — not the current project plan.** It predates the user-approved indicator decisions and local-only submission scope. Follow the current `docs/research/decision_log.md`, `docs/research/implementation_matrix.md`, and `docs/research/remaining_work.md` for current decisions; Snowflake work remains deferred.

> Paste everything below the line into an agentic coding assistant (e.g. Claude Code) opened at the repository root. It is written for one lead agent that delegates to subagents where the tool supports them; without subagents, run the workstreams in the same order yourself.

---

## Role
You are the **lead engineer** for a data-and-analytics project. Plan briefly, then build, test and validate the system described in the repository docs. Delegate independent workstreams to subagents in parallel, integrate their results, and keep the build green at every step. You own the final quality.

## Read first (in this order, before writing code)
1. `heat_economics.md`: the original project spec (problem, data, methods, expected outcomes).
2. `docs/thesis_outline.md`: the consolidated design, including the **technology decisions in §6, which are locked**.
3. `docs/ui_design_directives.md`: the UI rules (tokens, components, charts, honesty rules).
4. `docs/adr/0001-phase0-spikes.md`: feasibility spike results so far.
5. `docs/claims_register.csv`: every external figure and its verification status.
6. Existing code: `ingest/plfs.py`, `analysis/survey.py`, `analysis/heat.py`, `fixtures/synthetic_plfs.py`, `dbt/` (models, macros, tests), `tools/`, `tests/`, `Makefile`.

## Current state (already done and green; do not rebuild)
- **Tooling:** Python 3.11 venv via uv; `make build` (synthetic fixture → DuckDB → `dbt build`), `make test` (pytest), `make transpile-check` (DuckDB→Snowflake via sqlglot, plus banned constructs).
- **Built:** PLFS weights; usual-status and CWS classification; survey ratio estimator with linearised SEs and suppression flags; NWS heat-index macro; the synthetic PLFS generator with planted truth.
- **Verified:**
  - 48 tests pass.
  - Planted truth is recovered; 95% CI coverage is 95.25%.
  - SQL output equals the Python reference.
- **Feasibility:** the NASA POWER regional endpoint works (one tile, 0% missing).

## Locked decisions (do not reopen)
- **Local first:**
  - DuckDB + dbt (dbt-duckdb), then port to Snowflake (dbt-snowflake) on a 30-day trial with USD 400 in credits.
  - Portable SQL subset only: CASE not IFF, COALESCE not NVL, no PIVOT, no `::`, no ST_* in SQL.
  - Spatial work is done in Python (geopandas/rasterio/exactextract) and loaded as weight tables.
- **Front end:**
  - **No Streamlit.** Use Next.js (App Router) + React + TypeScript, TanStack Query, Vega-Lite (react-vega) and MapLibre GL.
  - One codebase with three data modes: `duckdb` (local dev), `snapshot` (static export, public) and `snowflake` (Snowflake App Runtime, later).
  - **Snowflake App Runtime and SPCS are not available on trial accounts.** Build the `snowflake` adapter and `app.yml` but don't deploy them; the public UI is the static snapshot.
- **Index:**
  - Exposure × Sensitivity × (1 − Adaptive capacity), geometric mean, winsorised min-max.
  - Robustness: 1,000 Dirichlet weight draws, alternative specifications, leave-one-out.
- **Survey publication rules:** suppress n < 100 or RSE > 25%; flag caution at RSE 15–25%.

## Hard rules
1. **Never fabricate data or results.**
   - Missing inputs become explicit placeholders or synthetic fixtures labelled as such.
   - Illustrative UI data carries an "Illustrative data" label.
   - Never put a number in docs, the brief or the UI unless it comes from a pipeline output or a claims-register entry.
2. **PLFS microdata is never committed or redistributed.** `data/` is gitignored; don't weaken the pre-commit block or `.gitignore`.
3. **Descriptive framing only.** No causal verbs ("causes", "drives", "leads to") in the brief or UI copy; add the lint.
4. **Keep the code honest:** don't loosen or skip tests to get green; fix the cause. If a spike fails, take the fallback in the plan and record it in the ADR.
5. **No secrets in the repo.**
   - Snowflake uses key-pair auth from environment variables.
   - Nothing is ever sent to the browser except snapshot data.
6. **Cost guard:**
   - Snowflake: X-Small warehouse, AUTO_SUSPEND=60, and a resource monitor of 150 credits.
   - Never leave anything running.
7. **Ask the human only for actions only they can take** (see "Human inputs"). Everything else, decide and proceed, and note assumptions in the ADR.
8. **Match the existing style:** small modules, a Python reference implementation for every SQL model, and tests next to the code.

## Human inputs (request these up front, then keep working on what isn't blocked)
- **H1:** PLFS 2025 unit-level files plus the layout workbook from microdata.gov.in (registration needed) → `data/raw/plfs/`.
- **H2:** whether Grid-India report PDFs are reachable from the user's network (or a VPN).
- **H3:** Snowflake trial credentials: account, user, key-pair path. **Ask only once Gate G3 passes.**
- **H4:** `git init` and a remote, if they want CI to run.

## Workstreams and subagents
Run streams in parallel where the dependency column allows. Give each subagent:
- the "Read first" list;
- its stream section;
- the shared contracts (below);
- the hard rules;
- its acceptance criteria.

Each subagent returns:
- a short report of files changed;
- the commands run and their output;
- the tests added;
- open risks.

| ID | Stream | Depends on | Subagent brief (summary) | Done when |
|---|---|---|---|---|
| **W1** | **Climate ingest** (`ingest/power.py`, `ingest/imd.py`) | none | NASA POWER regional tiles for India (about 9 tiles × T2M_MAX, T2M_MIN, RH2M, T2MWET, T2MDEW, 2010–2025). Use requests-cache + tenacity, cache everything, −999 → null, and polite rate limits. IMD via imdlib as a cross-check. Load `raw.power_daily_cell`, `raw.imd_*_cell`, with pandera contracts. | Full pull cached and reproducible offline; vcrpy replay tests; ADR S2 updated with timing and missing rate |
| **W2** | **Geo weights and crosswalk** (`geo/`) | none | WorldPop 2020 100 m → POWER grid × geoBoundaries ADM2 gives `raw.geo_cell_district_weight` and `raw.geo_district`. LGD codes; a rapidfuzz crosswalk (PLFS/MGNREGA ↔ LGD ↔ Census 2011) plus `dbt/seeds/crosswalk_overrides.csv`. A simplified GeoJSON (< 5 MB) for the UI. | Weights sum to 1 per district (±1e-6); national population within 2% of WorldPop; crosswalk match rate reported; ADR S4/S6 updated |
| **W3** | **Power ingest** (`ingest/gridindia_psp.py`, `ingest/cea_psp.py`) | H2 (Grid-India only) | pdfplumber (with camelot as fallback) parser for the state table, plus a regional evening-peak table if present. CEA monthly PSP or the India Data Portal mirror. Golden-file tests on stored sample PDFs. If Grid-India is unreachable, fall back to CEA monthly data and record it. | Monthly energy within ±2% of CEA; ADR S1/S1b decided |
| **W4** | **Labour and MGNREGA ingest** (`ingest/mgnrega.py`, PLFS real layout) | H1 (PLFS only) | MGNREGA district data (data.gov.in women's share; test whether monthly by-gender data exists). TUS 2024 published tables as a seed (ages 6+ base only). The official PLFS 2025 person CSV uses a separate chunked path in `ingest/plfs_csv.py`; preserve the 153-field CPERV1 layout in `fixtures/layouts/plfs_2025_layout.yaml`, validate it through `docs/contracts/plfs_2025_person_csv.yaml`, and load to `raw.plfs_person_2025_csv` without changing the synthetic source. Apply the PLFS README final weight `MULT / 100`; do not calibrate weights to an external population total. | PLFS CSV schema/local validation complete; ADR S3 recorded; official LFPR benchmark reproduced (see W4b). MGNREGA remains a separate partial-coverage descriptive stream |
| **W4b** | **Official PLFS benchmark seed and published-rate validation** | W4 | **Completed:** independent streaming recomputation gives female LFPR age 15+ **40.016962%** vs published **40.0%** (within ±0.5 pp); rural **45.879%** vs **45.9%**; urban **27.671%** vs **27.7%**. Evidence is recorded in `docs/research/evidence_register.csv` (E002) and `docs/adr/0001-phase0-spikes.md` (S3). Keep the distinct Appendix B design-based RSE comparison tracked as open; do not conflate it with point-estimate benchmark validation. | **Complete for point-estimate reproduction.** Direct comparison with MoSPI Appendix B RSE tables remains open |

### PLFS implementation status

- **Completed:** official PLFS weight correction (`MULT / 100`) and the separate, chunked official person-CSV ingestion path, including schema and local aggregate validation. These do not replace the synthetic or fixed-width pipelines.
- **Completed:** W4b point-estimate benchmark reproduction: female LFPR 15+ = 40.016962% vs published 40.0%; rural = 45.879% vs 45.9%; urban = 27.671% vs 27.7% (E002). **Still open:** direct comparison of design-based RSEs with MoSPI Appendix B. MGNREGA analytical integration and thesis workstreams remain separate follow-up work, not a pending LFPR benchmark.

| **W5** | **Module A marts** (dbt) | W1, W2, W3 | `clean.district_weather_daily` / `state_weather_daily` (population-weighted); `mart.state_warm_nights_year` (90th-percentile and ≥ 25 °C variants, trend); `mart.state_demand_temp_threshold` (hinge grid search τ 18–34 °C); `mart.state_night_sensitivity` (or a regional version). Python/statsmodels references plus tests. | dbt tests green; hinge τ recovered on simulated data; POWER vs IMD r ≥ 0.90 and |bias| ≤ 2 °C |
| **W6** | **Module B marts** (dbt) | W2, W4 (runs on the fixture before H1) | Extend `mart_plfs_estimates` (district/NSS region/state levels with the fallback rule, outdoor share, unpaid-helper share, earnings ratio). `mart.mgnrega_women_share_month`. | SQL equals Python; benchmarks within ±0.5 pp once real data is loaded |
| **W7** | **Index and validation** (`dbt/models/mart/mart_heat_exposure_index.sql`, `analysis/index_montecarlo.py`, `analysis/validation.py`, `analysis/lost_hours.py`) | W5, W6 | Index per §5.5 of the outline, with `geo_level` and `fallback_reason`. Monte Carlo (seeded in Python), Spearman across specifications, leave-one-out. `mart.validation_results` covering every check in outline §7.2. H1–H3 tests with bootstrap CIs. Claims gate: the build fails if the brief cites an unverified claim. | All validation rows computed; robustness table produced; null results reported as null |
| **W8** | **Web app** (`web/`) | contracts only, using the fixture snapshot; real data later | Implement `docs/ui_design_directives.md` exactly: 3 screens (Overview, State profile, Heat & grid), click-to-dig, a shared selection in the URL, the three data adapters, zod schemas from `docs/contracts/*.yaml`, `next build` static export. Plus Vitest, a Playwright smoke test and an axe accessibility check. | Every view renders from the fixture snapshot; suppressed values never render as 0; Lighthouse accessibility ≥ 95 |
| **W9** | **Snapshot and Snowflake port** (`tools/snapshot.py`, `snowflake/`) | G3, H3 | `bootstrap.sql` (role, warehouse, monitor, DB/schemas, stage), `load.py` (PUT/COPY with row-count checks), `dbt build --target sf`, Snowpark stored procedure `export_snapshot`, `make sf-rebuild` / `sf-parity`, cost log. Write `web/app.yml` for App Runtime but don't deploy it. | DuckDB vs Snowflake parity within rel 1e-6, ranks identical; the rebuild runs as one command; credits logged |
| **W10** | **Docs and brief** | W7 | Fill `docs/thesis_outline.md` [PENDING] sections from `mart.validation_results` and the marts only. Write a 2-page brief in `docs/brief/`; data dictionary generated from dbt docs plus contracts; README. Run the causal-verb lint. | Every number traces to a mart row or a verified claim |

**Parallelism plan (optimised):**
- **Wave 1 (now, in parallel):** W1, W2, W3, W4 (non-PLFS parts), W8 (against the fixture snapshot), plus the shared contracts. Write the contracts first; it's quick and the lead does it.
- **Wave 2:** W5 and W6 as soon as their inputs land.
- **Wave 3:** W7.
- **Gate G3 (historical plan):** all tests green, the transpile check clean, and point-estimate benchmarks reconciled. The PLFS LFPR benchmark is complete; the external Appendix B RSE comparison is separately documented as open. Snowflake remains deferred under the current project scope.
- **Wave 4:** W10, and wire W8 to the real snapshot.
- **Limit:** at most 4 subagents at once. Merge each one's work only after `make build test transpile-check` passes on the integrated tree.

## Shared contracts (the lead writes these before Wave 1)
- `docs/contracts/<table>.yaml` for every raw and mart table:
  - columns, types, units, keys, allowed values and nullability;
  - which suppression representation applies.
- From these, generate:
  - pandera schemas (ingest);
  - dbt model contracts plus tests;
  - zod schemas (web);
  - Snowflake DDL.
- **Snapshot format:** `web/public/data/<version>/manifest.json` (build time, git SHA, row counts, claim IDs) plus one JSON (or parquet, if large) per mart view the UI needs.
- **Suppressed values:** in data they're `{ "suppressed": true, "n": <int>, "rse": <float> }`, never `null` or `0`.

## Verification (run before declaring any stream done)
```
make build && make test && make transpile-check   # Python + dbt + portability
make test-slow                                   # CI-coverage simulation
cd web && npm ci && npm run test && npm run build && npx playwright test
make sf-rebuild && make sf-parity                # only after H3
```

## Reporting
- **After each wave:** a 10-line status covering what's done, test counts, what failed and how it was fixed, open human inputs, and the next wave.
- **At the end:** a table of the outline §7.2 validation checks with pass/fail and values, the robustness summary, the hypothesis verdicts, and known limitations. Don't round away failures.
