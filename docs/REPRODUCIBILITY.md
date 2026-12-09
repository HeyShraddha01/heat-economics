# Reproducibility

How to recreate the pipeline and dashboard from a clean machine. Two tiers are described: the
**synthetic** pipeline (reproducible from nothing but this repo) and the **full live-data** pipeline
(requires re-acquiring the raw inputs, which are Git-ignored by design).

## 1. Environment

- **Python 3.11** (managed with `uv`).
- **Node.js 20** (CI uses 20; locally the dashboard also builds on newer Node).
- **DuckDB** is the local engine; `dbt-core` + `dbt-duckdb` for transforms.

```bash
make setup   # uv venv --python 3.11 && uv pip install -e ".[dbt,dev,ingest]"
```

Python extras are declared in `pyproject.toml`: `ingest` (requests, pdfplumber, pandera, rapidfuzz,
xlrd), `geo` (geopandas, rasterio, exactextract), `dbt` (dbt-core, dbt-duckdb, sqlglot), `sf`
(dbt-snowflake — deferred), and `dev` (pytest, ruff, scipy, statsmodels).

## 2. Dependencies

- Python: pinned in `uv.lock` (install via `make setup`).
- Web: `cd web && npm ci` (lockfile `web/package-lock.json`).

## 3. Data acquisition

All raw inputs live under `data/raw/` and are Git-ignored. Re-acquire each before running the live
pipeline (see [`DATA_SOURCES.md`](DATA_SOURCES.md) for origins and terms):

- **PLFS 2025 microdata** — MoSPI NADA portal (free registration required; **do not redistribute**).
- **NASA POWER** — public API (`tools/acquire_nasa_power_q1_2026.py` extends the series).
- **WorldPop India 2020** — population raster.
- **geoBoundaries ADM2 2021** — district geometry.
- **LGD districts** — district code/name lookup.
- **MGNREGA FY 2025-26** — data.gov.in district-month files.
- **CEA PSP PDFs** and **CEA state energy CSV** — power supply/shortfall.
- **Grid-India daily PSP** — XLS/PDF daily reports.
- **TUS 2024** — published tables (unit microdata gated).

## 4. Pipeline execution

**Synthetic (no raw data required):**

```bash
make build            # synthetic PLFS fixtures -> data/heat.duckdb -> dbt build (models + data tests)
make test             # pytest (unit + dbt integration), excluding slow/network/snowflake
make test-slow        # full suite
make transpile-check  # compiled SQL must transpile DuckDB -> Snowflake
make check-claims     # claims gate: verify claims trace to verified sources and copy to snapshot
```

**Live data (machine with `data/raw/` populated):**

```bash
make grid-build             # Grid-India demand threshold / hinge analysis
make mgnrega-seasonality    # MGNREGA monthly seasonality
make snapshot               # rebuild web/public/data/snapshot.json from raw
make manifest               # rebuild docs/data_manifest.json
make check-claims
make test-slow
```

## 5. Dashboard

```bash
cd web
npm ci
npm run lint        # eslint
npm test            # snapshot contract check (verify_snapshot.mjs)
npm run build       # next build -> static export to web/out/
```

The static export produces `out/index.html`, `out/state.html`, and `out/grid.html`. Deployment is
Netlify (`netlify.toml`; base `web`, publish `out`).

## 6. Expected outputs

- `data/heat.duckdb`, `data/power_analytics.duckdb`, `data/mgnrega_analytics.duckdb` — DuckDB databases.
- `web/public/data/snapshot.json` — state index, claims, grid analysis, MGNREGA seasonality (v3).
- `web/public/data/district_snapshot.json` — 326 districts.
- `web/out/` — static dashboard build.

## 7. Known limitations

- `make build` reproduces only the **synthetic** pipeline; the live `snapshot.json` requires the raw
  data machine and the `grid-build`/`mgnrega-seasonality`/`snapshot` targets.
- Some acquisition steps need a network with access to Indian government portals (Grid-India,
  data.gov.in); PLFS microdata requires registration.
- District map geometry (geoBoundaries ADM2) and the 326-district estimates are committed; raw
  rasters/tables are not.
- See [`METHODOLOGY.md`](METHODOLOGY.md#9-limitations-and-future-work) for analytical limitations.
