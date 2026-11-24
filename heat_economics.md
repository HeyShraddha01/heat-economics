# Heat and Women's Work in India: Project Report

Oct 17, 2026 · @Shreya G K

> **Current implementation note (2026-11-24):** this file records the original project concept and planned work. Current indicator choices, implementation status, and open validation items are maintained in [`docs/research/decision_log.md`](docs/research/decision_log.md) and [`docs/research/implementation_matrix.md`](docs/research/implementation_matrix.md).

## 1. Intro

- **Project:** "Where heat meets women's work" – a state/district index of women workers exposed to heat in India, built in Snowflake
- **Problem**
  - More women are entering work fast: female participation (15+) rose from 30% (2019-20) to 40% (2025); rural from 33% to 45.9%
  - Growth sits in agriculture, self-employment and unpaid family work – the most heat-exposed jobs
  - India lost an estimated 247 billion potential labour hours to heat in 2024 (agriculture 66%, construction 20%); about USD 194 billion in potential income
- **Why now**
  - Record grid demand: 270.82 GW on 21 May 2026, vs about 180 GW in 2019
  - Night temperatures rising about twice as fast as daytime (IEA, June 2026)
  - Heat action plans cover 250 cities/districts in 23 states – built to prevent deaths, not protect livelihoods
- **The gap**
  - One commentary: none of 50+ gender indicators links extreme heat to women's economic participation (single source – verify)
  - Existing evidence is small-sample case studies: Ahmedabad, 11 Tamil Nadu districts, Delhi-NCR platform workers
  - No national state/district view found in our research
- **Two modules**
  - Module A: heat and grid stress (the night-demand story)
  - Module B: women's work, unpaid care and heat exposure
  - Combined: heat-exposure index for women workers
- **Audience**
  - Heat action plan planners, women's worker organisations, researchers
  - Portfolio piece showing ingestion, modelling and dashboarding end to end
- **Constraint:** Snowflake free trial – 30 days, USD 400 credits; Marketplace is a supporting source, not the backbone

## 2. Data sources

- **Snowflake Marketplace (free)**
  - Snowflake Public Data (Free): 90+ public-domain sources; free tier has a 3-month data lag
    - World Bank indicators (CO2, energy, life expectancy) – country level, for India vs peers
    - Our World in Data: emissions, carbon intensity of electricity – country level
    - ILO labour and WTO trade data – country-level benchmarks
    - NOAA daily weather: 100,000+ stations, 180 countries, since 2000; about half of stations report precipitation only – **test India temperature coverage first**
  - Weather Source samples: 1,000 US ZIP codes plus world city centres; frostbyte tile covers 15 countries/30 cities and was reported missing two weeks ago – unlikely to give district coverage
  - Ambee air quality/weather (listed July 2026): free vs licensed access unclear
- **Open Indian data – women and work (load into Snowflake)**
  - PLFS unit-level microdata (MoSPI portal): quarterly Apr–Jun to Oct–Dec 2025; 1,696,741 person records and 401,928 household records; district code included; free registration
  - PLFS annual report 2025 and monthly bulletins (September 2026 bulletin released 15 October)
  - Time Use Survey 2024 (MoSPI): paid vs unpaid minutes by gender
  - MGNREGA district-month administrative data, FY 2025-26 (April 2025–March 2026), consolidated from data.gov.in, “District-wise MGNREGA Data at a Glance”. Acquired and consolidated for 30 states/UTs and 555 districts; not nationwide. Andhra Pradesh is excluded because its available file is FY 2019-20; Chhattisgarh is unavailable; Madhya Pradesh and Uttar Pradesh were not downloaded. See `docs/MGNREGA_FY2025_26_guide.md` and `docs/README_data_notes.md` for coverage, processing and limitations.
- **Open Indian data – heat and power**
  - Grid-India daily power supply position reports: PDFs with state maximum demand, evening-peak demand
  - CEA state-level energy requirement/availability API (open attribution licence)
  - NASA POWER API: daily/hourly temperature, humidity; free, no authentication
  - IMD gridded data: rainfall 0.25° (1901–), temperature 1.0° (1951–); R package imdR aggregates to state/district
  - Optional: HiTIC-India, 1-km daily human thermal index 2003–2020 (2026 preprint)
- **Boundaries**
  - India Post PIN-code boundaries (GeoJSON, Open Government Licence)
  - District boundaries with matching codes still to source
- **Benchmarks (for validation, not inputs)**
  - HERA Ahmedabad report, Heat Watch/TISS Delhi-NCR survey, Tamil Nadu 11-district study, IIED survey, Lancet Countdown 2025
- **Caveats**
  - Figures come from search results, not primary pages opened – verify before publishing
  - Definition traps: usual status vs current weekly status; time-use figures differ by age base (305 vs 289 minutes)
  - PLFS, MGNREGA and boundary district identifiers differ. MGNREGA uses NREGA codes; use `state_code + district_code`, never district names, and do not match to PLFS or LGD without a separately validated and documented crosswalk.
  - Microdata terms of use: do not redistribute raw files
  - The acquired MGNREGA FY 2025-26 consolidation has partial coverage (30 states/UTs, 555 districts), cumulative-value and undated-snapshot limitations. It is not an all-India series; details are in the dataset guide.
  - MGNREGA FY 2025-26 spans April 2025–March 2026. NASA POWER now covers through March 2026 for the complete FY date window; that climate series has not been geographically joined to MGNREGA districts.

## 3. Methodologies

- **Pipeline in Snowflake**
  - Three layers: RAW → CLEAN → MART schemas
  - PLFS: stage files, COPY INTO, apply data dictionary, keep survey weights (multipliers)
  - Grid-India PDFs: extract tables with Python/Snowpark, validate totals against CEA figures
  - NASA POWER/IMD: pull outside Snowflake, then stage and load (avoids network-access setup)
  - Script every step – trial expires at 30 days and can be rebuilt in a fresh account
- **Module A: heat → grid**
  - Population-weighted temperature per state, not one point per state
  - Demand–temperature curve with a threshold model (IEA notes demand rises sharply once temperatures pass about 25°C)
  - Day vs night: compare maximum demand with evening-peak demand against minimum temperature
  - Warm-night counts per state per year; trend 2010 onward
  - Humidity-adjusted heat index vs dry-bulb temperature
  - Output: states where night demand responds most to heat
- **Module B: women's work**
  - Survey-weighted estimates only; no raw counts
  - Women workers by state/region: sector (agriculture, construction), status (own-account, unpaid helper, casual, regular), rural/urban
  - Compare participation measures side by side: usual status vs current weekly status
  - Distress test: unpaid-helper and agriculture shares vs earnings; evaluate both "distress" and "not distress" claims
  - Time use: paid vs unpaid minutes by gender
  - MGNREGA: women's share of programme person-days by month; seasonality vs heat. These measure participation in this programme, not total women's employment. Do not combine their denominators with PLFS. MGNREGA does not measure workplace heat exposure; do not assume all programme work is outdoor or equally heat-exposed. Initial climate comparisons are descriptive, not causal.
- **Integration: heat-exposure index for women workers**
  - Current exposure = normalized heat-day/warm-night climate × outdoor-work share; the user-selected formula remains provisional and its composite output is withheld from the dashboard.
  - Current sensitivity = unpaid-helper share. MGNREGA person-days remain descriptive programme-participation evidence and are excluded from the composite; TUS published tables are context only, not an index input.
  - Current adaptive-capacity assumption = inverse normalized CEA state energy shortfall as a grid-adequacy proxy; it is not household cooling access and local source provenance remains open.
  - Normalise, rank, test weight sensitivity
  - Geography: district only if PLFS sample size is adequate; otherwise state or NSS region
- **Validation**
  - Compare against benchmarks: Ahmedabad 7% wage loss, Tamil Nadu 3.8 → 5.8 hours lost, Lancet 247 billion hours
  - Illustrative lost-hours estimate clearly labelled as modelled
  - Keep claims descriptive – correlation, not causation
- **Visualisation**
  - Streamlit-in-Snowflake dashboard: map of the index, demand vs temperature, warm-night trends, women's work composition
  - Two-page brief for heat action plan planners
- **30-day plan**
  - Week 1: ingest and validate
  - Week 2: Modules A and B
  - Week 3: index and validation
  - Week 4: dashboard, brief, README
  - Cost control: smallest warehouse, short auto-suspend
- **Skills exercised**
  - SQL window functions, ELT, PDF parsing, geospatial joins
  - Survey weighting, threshold regression, index design
  - Dashboarding and policy communication

## 4. Expected outcomes

- **Deliverables**
  - Snowflake database with rebuild scripts
  - Streamlit dashboard
  - Two-page policy brief
  - Repository with README and data dictionary
- **Left-field findings and impact – heat and grid**
  - Night is the new peak problem
    - Data: night temperatures rising about twice as fast as day; 4 a.m. net load only about 10% below the 8 p.m. peak; cooling can drive up to a third of use on hot nights
    - Impact: solar cannot cover nights – storage and night capacity become the planning priority
  - Warm nights hit unevenly
    - Data: 35 of 36 states/UTs warming at night (about 0.21°C per decade, 2010–2024); Bhopal and Jaipur +7 warm nights, Delhi +6, Chennai +4
    - Impact: targets for cool roofs, which cut indoor temperatures 2–5°C in Ahmedabad and Hyderabad low-income housing
  - ACs are a quarter of peak load
    - Data: 60–70 GW today; 15.4 million sold in 2025; projected 120 GW by 2030 and 180 GW by 2035 without efficiency standards; propane units use about three-quarters of the electricity
    - Impact: efficiency standards and refrigerant choice move tens of GW
  - AC ownership data disagree
    - Data: 4.9% of households (2020-21 survey) vs 24 units per 100 households (IEA)
    - Impact: demand forecasts rest on a shaky baseline – a data-quality exhibit in itself
- **Left-field findings and impact – women's work**
  - Participation rise is real, but its quality is contested
    - Data: unpaid family helpers explain nearly half of the 2022-23 rise; self-employed share of rural women workers 60% → 73% (2011-12 to 2023-24); women earn about a third of men's self-employment income; a counter-paper argues it is not distress
    - Impact: testing both views with microdata informs jobs policy either way
  - The measure changes the story
    - Data: rural female participation 45.9% (2025 annual, usual status) vs 38.9% (September 2026 monthly, weekly status)
    - Impact: prevents mis-reporting; shows why definitions must be shown
  - Care burden is the hidden constraint
    - Data: 289 vs 88 minutes a day unpaid domestic work; 81.5% of women vs 27.1% of men take part; unpaid work valued at 15–17% of GDP (notional estimate)
    - Impact: time poverty limits women's ability to adapt to heat
  - MGNREGA is women's largest wage-work source – and outdoors
    - Data: women 58.15% of person-days (2024-25); Kerala/Tamil Nadu in the 80s–90% vs UP/MP/Maharashtra low 40s; 41% of payments late (2024-25, secondary source)
    - Impact: heat-adjusted work hours and on-time pay are concrete levers
  - Reliable power helps women's work
    - Data: studies find reliable electricity raises women's employment and cuts time on home production
    - Impact: gives the adaptive-capacity layer and ties the grid module to women
- **Left-field findings and impact – heat × women**
  - Women are concentrated in the most heat-exposed work
    - Data: women are 55% of the agricultural workforce (Oxfam-cited paper); agriculture is 66% of heat-lost hours
    - Impact: compound exposure that national heat metrics miss
  - Heat costs women wages and time
    - Data: Ahmedabad informal women lose about 7% of annual wages and add 120 minutes of unpaid work on heatwave days; Tamil Nadu hours lost 3.8 (winter) → 5.8 (summer); Delhi-area survey: 90% cut hours, borrowing nearly doubled, women took on more debt
    - Impact: supports income-protection tools such as the parametric heat insurance pilots already run for informal women workers
  - Policy blind spot
    - Data: heat action plans were built around mortality; marginalised groups face about 150% higher work-time heat exposure; no gender-heat indicator among 50+ (single source)
    - Impact: first national view could feed gender-responsive heat action plans
- **Hypotheses to test (not claims)**
  - Highest-risk areas combine many heat days, high women's agricultural/unpaid share and weak power reliability – rural states with fast recent gains (Bihar, UP, West Bengal) are candidates
  - Women's MGNREGA person-days shift in peak-heat months
  - Night demand per °C is steeper in warm-night states
- **Risks and mitigations**
  - District sample too small → report state or NSS region
  - Marketplace weather gaps → NASA POWER/IMD
  - District code mismatch → build crosswalk early
  - Secondary-source figures → verify against primary reports
  - Trial expiry → scripted rebuild
  - Causal over-reach → descriptive framing only
- **Open questions**
  - Her strongest skill area and goal (portfolio, job search, coursework)
  - Audience: public brief or private portfolio

## Sources

- [Snowflake Public Data (Free)](https://app.snowflake.com/marketplace/listing/GZTSZ290BV255/snowflake-public-data-products-snowflake-public-data-free)
- [Snowflake Data Docs – NOAA](https://data-docs.snowflake.com/foundations/sources/noaa/)
- [Snowflake Data Docs – World Bank](https://data-docs.snowflake.com/foundations/sources/world-bank)
- [Snowflake Data Docs – Our World in Data](https://data-docs.snowflake.com/foundations/sources/owid)
- [IEA – India's electricity demand grows at night](https://www.iea.org/commentaries/india-s-electricity-demand-grows-at-night-managing-rising-cooling-demand)
- [Down To Earth – heatwaves push India's grid into uncharted territory](https://www.downtoearth.org.in/amp/story/energy/heatwaves-urban-heat-push-indias-grid-into-uncharted-territory)
- [Outlook Business – how extreme heat is rewiring India's power demand](https://www.outlookbusiness.com/economy-and-policy/how-extreme-heat-is-rewiring-indias-power-demand)
- [Carbon Brief – efficient air conditioning](https://carbonbrief.org/analysis-energy-efficient-air-conditioning-could-save-indian-homes-69bn-rupees-a-year)
- [PLFS microdata portal](https://microdata.gov.in/NADA/index.php/catalog/292/variable/V8)
- [PLFS Annual Report 2025 (PIB)](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2246009&lang=1&reg=3)
- [Time Use Survey 2024](https://www.businesstoday.in/india/story/time-use-survey-women-take-on-most-of-household-and-caregiving-work-465946-2025-02-25)
- [Extreme Heat and Women's Work](https://enewsroom.in/climate-crisis-impact-on-womens-work-in-india/)
- [Extreme heat is quietly pushing women out of work](https://www.newslaundry.com/2026/05/18/extreme-heat-is-quietly-pushing-women-out-of-work)
- [Macroscan – Women's employment](https://mail.macroscan.org/fet/jan25/pdf/Womens_Employment.pdf)
- [IEG working paper on female participation](https://iegindia.org/upload/publication/Workpap/WP462.pdf)
- [MGNREGA women's share](https://anantamias.com/women-in-mgnregs/)
- [Electrification and women's empowerment (Energy Journal)](https://research.cbs.dk/en/publications/electrification-and-socio-economic-empowerment-of-women-in-india-2/)
- [NASA POWER](https://power.larc.nasa.gov/llms.txt)
- [IMD gridded data via imdR](https://cran.r-universe.dev/imdR/doc/manual.html)

Figures taken from search results; primary pages not yet opened – verify before publishing.
