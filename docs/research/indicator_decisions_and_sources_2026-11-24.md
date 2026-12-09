# Indicator decisions and supporting sources

**Reviewed:** 2026-11-24
**Purpose:** record the research basis and limits for three project choices: the adaptive-capacity proxy, the two women’s-work indicators, and the fixed 25°C warm-night sensitivity count. This note documents the decisions and does not change the underlying data or formula.

## Decisions for this version

1. **Retain adaptive capacity.** Treat state electricity adequacy as a provisional indicator of the resources that may help people cope with heat. The current measure is only a proxy; the local portal-mirror state CSV has an unconfirmed original source, units, and reporting basis (including whether values are actual or anticipated).
2. **Retain both labour indicators.** Keep outdoor-work share and unpaid-helper share as separate project measures. Their observed correlation is high, so the index may give additional weight to related agriculture and unpaid-family work patterns. This is an accepted limitation, not evidence that the two measures are identical.
3. **Retain the fixed 25°C night threshold as a sensitivity measure.** The threshold has support as a plausible heat/sleep stress marker, but it is not a universal health threshold, a locally calibrated anomaly, or a standard percentile-based warm-night index.
4. **Use the Survey of India Political Map as a visual reference.** Both the state and district dashboard map layers currently use the ODbL geoBoundaries India ADM2 2021 geometry (`india_district_states.json` dissolved from `india_districts.json`); the separate NWIC shapefile is excluded from Git pending reuse-term confirmation. The official political-map PDF is a visual reference, not vector source geometry.

## 1. Adaptive capacity

### What the model assumes

The project assumes that lower electricity shortfall can support greater capacity to cope with heat. The current state-level proxy is defined as:

```text
adaptive_capacity_proxy = 1 − normalized_energy_shortfall
vulnerability_contribution = 1 − adaptive_capacity_proxy
```

Therefore, a larger measured shortfall lowers the proxy and increases the model’s capacity-related vulnerability contribution. This is an explicit project assumption about a supporting resource; it is not a direct measure of household adaptation, cooling access, or worker protection.

### Why the assumption is reasonable

- The World Bank climate-risk guidance identifies access to active cooling and adequate electricity to operate it, as well as the ability to pay energy costs, as factors associated with heat adaptive capacity.
- The World Bank’s household energy-access framework separates electricity connection from capacity, hours of availability, reliability, and quality. This supports treating “electricity access” as multidimensional rather than assuming that a grid connection alone provides cooling.
- A 2026 rural-India study using household panel data from six states finds that heat burden is associated with cooling-device ownership and with electricity service duration, reliability, and voltage quality. It supports the relevance of energy access in the heat context, but it does not validate this project’s CEA-derived state measure.
- The Central Electricity Authority’s Load Generation Balance Report defines requirement and availability as system-level supply-position measures. This is the conceptual level of the proxy, not a household-level service measure.

Sources:

- [World Bank Climate Change Knowledge Portal guidance note](https://climateknowledgeportal.worldbank.org/guidance-note)
- [World Bank, Measuring Energy Access: A Guide to Collecting Data Using the Core Questions on Household Energy Use](https://documents1.worldbank.org/curated/en/557341633679857128/pdf/Measuring-Energy-Access-A-Guide-to-Collecting-Data-Using-the-Core-Questions-on-Household-Energy-Use.pdf)
- [Chindarkar, Raina & Taraz, “Temperature and energy access: Evidence from rural India,” *Energy Research & Social Science* (2026)](https://www.sciencedirect.com/science/article/pii/S2214629626003865)
- [Central Electricity Authority, Load Generation Balance Report 2023–24](https://www.cea.nic.in/api/dashboardReports/view-pdf/en/28218ccf-e796-47b8-a4a9-c7705191f81b)
- [IPCC AR6 WGII, Cities, settlements and key infrastructure](https://www.ipcc.ch/report/ar6/wg2/chapter/chapter-6/)

### Limits and data decisions still open

- The CEA state CSV is a local portal mirror and is not yet tied to a verified original CEA file, unit definition, or reporting basis; it is not confirmed as an actual or anticipated series. The references above support the *concept*; they do not validate that local CSV. Retain its indicator only as a provisional assumption.
- State-level energy adequacy does not directly tell us whether households have electricity at the hours they need it, can afford it, own cooling equipment, or have a cool place to rest.
- Grid-India daily reports are not substituted into the index: their coverage and geography do not currently supply a validated, state-matched household-relevant series.
- Keep the displayed name “Adaptive capacity” with the short visible definition: **“Assumes stronger grid adequacy supports coping with heat.”** The detail icon opens this full explanation and source list.

## 2. Women’s work indicators

### What the measures represent

- **Outdoor-work share:** a project-defined share of employed women whose selected industry or work-status categories are treated as outdoor work. It indicates work context; it is not a count of hours spent outdoors or a direct heat dose.
- **Unpaid-helper share:** employed women whose PLFS employment status is unpaid family helper / contributing family worker. It is an employment-status measure, not unpaid domestic work or care hours.

WHO’s occupational heat guidance supports outdoor work as a relevant heat exposure context. ILO labour-statistics guidance describes contributing family workers as commonly lacking formal contracts and social-protection features. These sources support the distinct concepts behind the measures, not the project’s exact operational category choices.

### Why both are retained

The project’s state estimates show correlation between outdoor-work share and unpaid-helper share (**Pearson r = 0.70; Spearman ρ = 0.74**). Both are influenced by agricultural and unpaid-family work patterns. Keeping both can therefore give related labour-structure patterns extra influence in the composite. The user has chosen to retain both; this note records the overlap so the result is interpreted transparently. The existing alternative specification and comparison are recorded in the exposure-methodology report.

Sources:

- [WHO, Workplace heat stress](https://www.who.int/news-room/questions-and-answers/item/workplace-heat-stress)
- [ILO, Labour Force Statistics: contributing family workers and vulnerable employment](https://ilostat.ilo.org/databases/lfs/description/)
- [MoSPI, PLFS 2025 Annual Report](https://www.mospi.gov.in/uploads/publications_reports/publications_reports1780040415321_0624fb13-fb47-40bc-b470-7c7e9635c3ef_PLFS_2025_F_REV_29052026.pdf)
- [PLFS 2025 public-use microdata catalogue record](https://microdata.gov.in/nada/index.php/catalog/284)
- [Project exposure methodology and specification comparison](exposure_methodology_report.md)

### Dashboard copy

Keep the cards brief and factual:

- “Employed women in selected outdoor-work categories.”
- “Employed women classified as unpaid family helpers.”

Place one info icon beside the labour section heading. Its detail view should show these definitions, the source links, the project correlation, and the retained double-representation caveat.

## 3. Fixed 25°C warm-night sensitivity count

### What the model assumes

The measure counts nights for which daily minimum temperature is **≥ 25°C**. It is retained as a fixed sensitivity threshold to capture very warm nights across state-years, without fitting a state-specific climatological threshold.

### Evidence supporting the choice

- An Indian National Centre for Disease Control training manual associates minimum temperatures above 25°C with delayed sleep onset.
- A Bhubaneswar time-series study found that the effect of high daytime temperature on mortality increased on days when minimum temperature exceeded 25.6°C (the study’s median threshold). This is one-city evidence and does not establish 25°C as a national breakpoint.
- The global study “Rising temperatures erode human sleep globally” reports increased short-sleep risk at night-time temperatures above 25°C. This supports a sleep-stress rationale, not a universal health threshold.

Sources:

- [NCDC, Training Manual for Medical Officers](https://ncdc.mohfw.gov.in/wp-content/uploads/2025/01/2-Training-Manual-for-Medical-Officers.pdf)
- [Bhubaneswar study: ambient heat and all-cause mortality thresholds](https://pubmed.ncbi.nlm.nih.gov/30855980/)
- [Minor et al., “Rising temperatures erode human sleep globally,” *One Earth* (2022)](https://doi.org/10.1016/j.oneear.2022.04.008)

### Important distinction

The project’s fixed 25°C count is not the standard ETCCDI/Copernicus climate-index definition of warm nights. Copernicus defines **TN90p** using a local calendar-day 90th percentile and defines **tropical nights** as daily minimum temperature above 20°C. India Meteorological Department warm-night criteria are anomaly based. The project does not currently have the IMD 1991–2020 daily baseline needed for a local percentile calculation.

Sources:

- [Copernicus Climate Change Service, climate-indices dictionary](https://surfobs.climate.copernicus.eu/userguidance/indicesdictionary.php)
- [NASA POWER, climate-indicator parameter definitions](https://power.larc.nasa.gov/docs/methodology/data/derived/climate-indicator-parameters/)
- [NCDC, Training Manual for the State Nodal Officer: IMD heat-wave and warm-night criteria](https://www.ncdc.mohfw.gov.in/uploads/pdf/heat16.pdf)
- [Project formula registry](formula_registry.md)

### Dashboard copy

Keep the chart subtitle **“Minimum temperature ≥ 25°C · nights per year”** and place an info icon beside “Warm-night sensitivity.” The opened detail should contain the evidence, the difference from TN90p/tropical nights, and the missing IMD baseline note.

## 4. Political-map reference and rendered geometry

The [Survey of India Political Map of India](https://surveyofindia.gov.in/pages/political-map-of-india/1000) is the chosen official visual reference for the dashboard. It is a map reference, not vector geometry, and a formal overlay comparison has not been completed. Both state and district interactive map layers use the ODbL geoBoundaries India ADM2 2021 geometry (`web/public/data/india_district_states.json` and `india_districts.json`), while the user-supplied NWIC state-boundary shapefile remains excluded from Git until its reuse terms and OVSF/1M/7 provenance are confirmed. Preserve that distinction in any attribution and data-source statement.

- [Survey of India Political Map of India](https://surveyofindia.gov.in/pages/political-map-of-india/1000)
- [NWIC State Boundary dataset](https://nwdp.nwic.gov.in/dataset/state-boundary)
- [Project geographic coverage and processing notes](geographic_coverage_report.md)

The dashboard’s map info icon should open the existing boundary source entry, which lists the NWIC geometry source, processing steps, and official Survey of India map reference.

## Related project records

- [`decision_log.md`](decision_log.md): decision status and project approval record.
- [`final_calculation_freeze.md`](final_calculation_freeze.md): exact frozen variable definitions and formula.
- [`exposure_methodology_report.md`](exposure_methodology_report.md): correlation and alternative labour-component specification.
- [`source_inventory.md`](source_inventory.md): local datasets, coverage, and provenance status.
- [`geographic_coverage_report.md`](geographic_coverage_report.md): map source, geometry processing, coverage, and open verification items.
