# ADR 0001: Phase 0 feasibility spikes

Status: open. Fill in each row as spikes run; the decision column drives the fallbacks in the plan.

| Spike | Result | Decision |
|---|---|---|
| S1 Grid-India PSP PDFs reachable, state table parses, ±2% vs CEA | | |
| S1b State evening-peak column exists | | |
| S2 NASA POWER regional pulls (-999 < 1%, cacheable in < 1 day) | 2026-10-17: tile 20–30°N × 75–85°E, T2M_MAX, May 2024 → HTTP 200 in 0.5 s, 357 cells × 31 days, 0% missing; min −2.8 °C is the Himalayan corner. Full multi-year pull not yet timed. | Provisional GO; confirm with a full-year, all-parameter pull |
| S3 PLFS 2025 layout; 1,148,634 rows; weighted total 1.40–1.50 bn; female LFPR 40.0% ±0.5 pp | | |
| S4 District crosswalk ≥ 95% auto-match | | |
| S5 MGNREGA women's person-days by district × month | | |
| S6 Population weights sum to 1 per district; national pop within 2% | | |
| S7 SPCS available on trial to host the React + API container | 2026-10-17 research: SPCS not supported on trial accounts (Snowflake tutorial prerequisites, GA blog). Public endpoints require Snowflake-user login and cannot auto-suspend. | NO-GO for SPCS. Snowflake App Runtime (Next.js) also not on trial: deploy when a paid account exists; public static snapshot meanwhile (plan §7b) |
| S8 NOAA India stations with TMAX (trial day 1) | | |
