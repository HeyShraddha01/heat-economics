# Geographic coverage report

Audit of the district crosswalk and population weighting. Findings consolidated from an
independent sub-agent audit, verified by the lead.

## State-boundary map source and redistribution status

- Both state and district map views use the geoBoundaries India ADM2 2021 geometry. The state view uses the state-outline asset dissolved from the district polygons; it does not load the separate NWIC state shapefile.
- `web/public/data/india_district_states.json` contains those state outlines and is derived from the ODbL dataset described in `web/public/data/BOUNDARIES_NOTICE.md`. It is used by the state map, district-map builder, and state snapshot helpers so those workflows do not require the ignored NWIC GeoJSON.
- Official reference used for this review: Survey of India, [Political Map of India catalog](https://surveyofindia.gov.in/pages/political-map-of-india/1000), English 13th Edition/2026, scale 1:4,000,000; direct [PDF download](https://surveyofindia.gov.in/UserFiles/files/POL_MAP_4M_ENGLISH_13thEdn2026%281%29.pdf). The PDF was retrieved 2026-12-07 and visually inspected; the local copy and checksum are recorded in `data/raw/survey_of_india/source_metadata.json` (ignored raw data). The map notes that some state boundaries are interpreted and that J&K administrative boundaries remain unauthenticated. It is a reference, not an independent adjudication of disputed boundaries.
- A georeferenced geometry overlay against the geoBoundaries assets was not completed. The official reference available here is a cartographic PDF, while this project has the geospatial GeoJSON; no installed GIS stack or georeferencing workflow was available in the existing environment. Keep the overlay check open. The official map needed for that check is already available at the direct link above; the 2026 PDF is retained locally for reference only.
- The user-supplied NWIC State Boundary shapefile contains 36 State/UT features in EPSG:7755 and its metadata attributes the source agency to Survey of India; the file has not been established as catalogue product OVSF/1M/7. `tools/reproject_nwic_state_boundaries.py` converts that source to EPSG:4326, repairs the invalid Andhra Pradesh ring, and simplifies geometries by 100 metres. Its output `web/public/data/india_states.json` is ignored and is not needed to run or build the dashboard.
- NWIC metadata labels the license “Other (Open),” but the supplied archive has no detailed reuse terms. **Do not upload or redistribute the NWIC-derived state GeoJSON until the applicable terms are confirmed.**

## District map source and boundary treatment

- The district view uses the local geoBoundaries India ADM2 2021 source. Its metadata identifies Pathways Data Pvt. Ltd./LGDirectory as source and specifies ODbL 1.0. The processed geometry-only assets are `web/public/data/india_districts.json` and `web/public/data/india_district_states.json`; attribution and the license are recorded in `web/public/data/BOUNDARIES_NOTICE.md`. Retain the geoBoundaries geometry and ODbL attribution; do not introduce NWIC-derived geometry without confirmed reuse terms.
- The source contains 735 features, including one unlabeled `DATA NOT AVAILABLE` polygon. The district layer contains the 734 named districts assigned to 36 state/UT polygons. The unlabeled polygon is omitted from district fills but retained when dissolving Ladakh's outer outline, preserving that northern boundary without inventing a district name. Jammu & Kashmir and Ladakh remain separate solid outlines; no dashed territorial styling is added.
- The district measure snapshot is separate from the ODbL geometry and contains 326 districts with component/climate/labour measures. It does not expose the provisional district composite or rank. District polygons without a joined measure remain grey. In the dashboard, Jammu & Kashmir is dissolved to one uniform grey region; its district fills and internal district borders are hidden, while its solid outer boundary remains. Ladakh remains a separate mapped union territory.
- `make district-map-assets` regenerates the assets from the local source GeoJSON, the included geoBoundaries-derived state outlines, and `mart.heat_vulnerability_district` table. The source has a 2021 vintage and has not been formally overlaid against the Survey of India political map.

## Crosswalk coverage

| Source | Total | Exact | Ambiguous | Unresolved |
|---|---|---|---|---|
| PLFS → LGD | 771 | 700 | 0 | 71 |
| MGNREGA → LGD | 555 | 496 | 0 | 59 |

Unresolved records are **preserved** (never force-matched); fuzzy candidates are
produced for manual review only. See `unresolved_mappings.md`.

## Curated override audit (`geo/population_weights.py`)

- 64 `DISTRICT_STATE_OVERRIDES` + 11 `DISTRICT_RENAMES` entries. All state assignments
  were checked against the LGD list (785 rows).
- **Real bug found and documented:** `BIJAPUR → VIJAYAPURA` collides across states —
  geoBoundaries has a Bijapur in both Chhattisgarh and Karnataka. Name-only resolution
  rewrites both to Karnataka, mis-assigning Chhattisgarh's Bijapur (~250k). This is the
  minimal-error choice (the reverse would mis-assign Karnataka's ~2.5M district); a
  geometry-based disambiguation is deferred.
- Two dead rename entries (`MANGALORE`, `HUBLI DHARWAD`) removed.
- Cross-state name collisions also affect the exact-match path (Bilaspur CG/HP,
  Balrampur UP/CG, Pratapgarh UP/RJ, Hamirpur HP/UP, Aurangabad MH/BR); all are small
  districts and only shift state totals at the ~0.02% level.

## Population reconciliation

- Raster is population **counts** (no area-scaling needed).
- Area-weighted state total **1,407.7M** equals the district total; the earlier
  centroid assignment under-counted (1,290.8M) and missed 5–6 sub-grid states/UTs.
- **Centroid assignment is rejected**; area-weighted (exact-extract per polygon) is the
  implemented method (`geo.population_weights.build_state_weights`).

## District-level PLFS reliability

District estimates are design-valid **only where `bstrm` starts `D`** (district is the
basic stratum). The local PLFS district mart and 326-row district component table are
available; the dashboard maps only these matched component/climate/labour values. The
district composite and rank remain withheld.
