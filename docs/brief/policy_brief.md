# Where Heat Meets Women's Work

**A Sub-National Heat-Exposure Index and Policy Brief for Women Workers in India**

*Policy Brief · Provisional Local Research Edition (25 November 2026)*
*Author: [Author Name] · Interactive Atlas: [Live URL] · Code & Manifest: [GitHub / Zenodo DOI]*

> **Key Takeaway:** Across India, rising female workforce participation (**40.0%** in 2025, `C001`) coincides with high concentrations of women in outdoor and unpaid family work in the exact states experiencing 136–179 danger-heat days and 73–144 warm nights per year. Across 1,000 weighting simulations, **Jharkhand, Rajasthan, Bihar, and Uttar Pradesh** remain in the highest provisional vulnerability quartile **94–100%** of the time. Heat Action Plans designed around mortality alone miss this livelihood and unpaid-care overlap. *All findings describe state-level co-occurrence, not causal effects.*

---

## 1. Why This Matters Now

India's women are entering the workforce in heat-exposed sectors at the same moment thermal stress is intensifying both during work hours and overnight:

- **Rising participation in vulnerable work:** All-India female labour force participation (age 15+, usual status) reached **40.0%** in 2025 (`C001`)—up from **30.0%** in 2019–20 (`C008`), with rural female participation at **45.9%** (`C002`, vs. **33.0%** in 2019–20, `C009`) and urban participation at **27.7%** (`C005`). Under the 7-day Current Weekly Status basis, rural female participation stood at **38.9%** in September 2026 (`C006`).
- **Large economic heat toll:** The Lancet Countdown estimates **247 billion** potential labour hours lost to heat in India in 2024 (`C013`), heavily concentrated in agriculture and construction—sectors where rural women are disproportionately represented. Women also account for **58.15%** of MGNREGA person-days in FY 2024–25 (`C016`).
- **A second shift at home:** Beyond paid or farm labour, India's Time Use Survey 2024 shows **81.5%** of women versus **27.1%** of men aged 6+ perform unpaid domestic work daily (`C011`), averaging **289 minutes/day** for female participants versus **88 minutes/day** for male participants (`C007`)—a **3.3×** time gap that narrows overnight rest during warm nights.
- **Summer grid strain:** All-India peak electricity demand reached **270.82 GW** on 21 May 2026 (`C017`), underscoring summer cooling pressure while state-level power adequacy remains uneven.

## 2. Data and Provisional Index Design

We built an open, tested DuckDB + dbt + Next.js pipeline combining four public/official data streams (keeping restricted PLFS microdata strictly private under MoSPI terms):

1. **Climate (NASA POWER, 2015–2025; 21.67M cell-days):** Population-weighted (WorldPop 2020 area-weighted) annual counts of **danger-heat days** (NWS Heat Index ≥ 41°C using daily `Tmax` and daily-mean `RH2M`) and **warm nights** (`Tmin ≥ 25°C` sensitivity threshold).
2. **Women's Work (PLFS 2025):** Design-weighted (`MULT / 100`, SRSWR ratio-MSE) state and design-valid district estimates (326 matched districts) for women's LFPR, **outdoor-work share** (agriculture NIC 01, construction NIC 41–43, or casual labour), and **unpaid family-helper share** (status 21). Point estimates reproduce official MoSPI 2025 benchmarks (`40.017%` vs. `40.0%` national; `45.879%` vs. `45.9%` rural; `27.671%` vs. `27.7%` urban).
3. **Grid Adequacy Proxy (CEA State CSV, 2020–2023):** `Adaptive capacity (AC) = 1 − normalized energy shortfall`. Three territories lacking matched CEA state series (Jammu & Kashmir, Ladakh, Andaman & Nicobar Islands) are excluded rather than imputed, leaving **33 joined states/UTs**.
4. **Provisional Composite & Robustness:** `HVI = max((E × S × (1 − AC))^(1/3), 0.01)` with p2/p98 winsorized min-max inputs (`E = climate × outdoor_share`, `S = unpaid_helper_share`). Uncertainty is quantified via **1,000 Dirichlet(1,1,1) weight draws** plus two sensitivity specifications: **Spec B** (climate-only Exposure + combined labour Sensitivity; Spearman `ρ = 0.957` vs. baseline) and **No-AC** (`E × S` only; `ρ = 0.825`).

## 3. Core Findings (33-State Provisional Index)

| Rank | State | Composite (0–1) | 90% Rank Interval | Quartile Stability | Spec B / No-AC Rank | Avg Heat Days / Warm Nights | Outdoor / Unpaid Share | Grid Adequacy (AC) |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| **1** | **Jharkhand** | **0.721** | 1–4 | 100% | #1 / #2 | 136 / 73 | 80.6% / 51.0% | 0.00 |
| **2** | **Rajasthan** | **0.554** | 1–3 | 100% | #2 / #1 | 161 / 111 | 83.9% / 42.0% | 0.58 |
| **3** | **Bihar** | **0.469** | 2–6 | 100% | #3 / #3 | 179 / 144 | 74.2% / 32.4% | 0.66 |
| **4** | **Uttar Pradesh** | **0.418** | 3–9 | 94% | #4 / #7 | 172 / 135 | 77.1% / 26.9% | 0.70 |
| 5 | Madhya Pradesh | 0.326 | 4–12 | 72% | #8 / #6 | 111 / 68 | 79.2% / 42.9% | 0.87 |
| 6 | Gujarat | 0.308 | 5–12 | 66% | #6 / #9 | 178 / 119 | 62.0% / 24.3% | 0.83 |
| 7 | Andhra Pradesh | 0.286 | 6–14 | 60% | #7 / #10 | 189 / 98 | 61.5% / 21.7% | 0.84 |
| *17* | *Tamil Nadu (contrast)* | *0.153* | *12–22* | *63%* | *#13 / #16* | *209 / 61* | *51.5% / 13.8%* | *0.94* |
| *22* | *Kerala (contrast)* | *0.115* | *17–24* | *99%* | *#19 / #21* | *78 / 83* | *38.3% / 10.1%* | *0.90* |
| *28* | *Delhi (contrast)* | *0.011* | *26–31* | *98%* | *#29 / #29* | *161 / 123* | *5.6% / 4.6%* | *0.96* |

*Source: Project v3 aggregate snapshot (`web/public/data/snapshot.json`) and 1,000-draw robustness run (`docs/research/robustness_report.md`).*

### Three Cross-Cutting Observations
1. **Concentration at the top is robust to weighting:** Jharkhand, Rajasthan, Bihar, and Uttar Pradesh stay in the top quartile across **94–100%** of weighting draws. By contrast, states such as Odisha (interval 5–26), Himachal Pradesh (8–30), and Nagaland (2–20) are highly weight-sensitive—showing why point ranks should never be reported without uncertainty ranges.
2. **Occupational structure separates similar climates:** Delhi (`161` heat days, `123` warm nights) and Rajasthan (`161` heat days, `111` warm nights) face nearly identical thermal loads, yet sit at opposite ends of the index (`#28` vs. `#2`) because **83.9%** of employed women in Rajasthan work outdoors and **42.0%** are unpaid family helpers, versus **5.6%** and **4.6%** in Delhi. Across all 33 states, outdoor-work share and unpaid-helper share correlate strongly (`r = 0.70`, Spearman `ρ = 0.74`).
3. **Warm nights and macro grid limits point to an adaptation blind spot:** Coastal and eastern states experience severe overnight heat (West Bengal `155`, Bihar `144`, Uttar Pradesh `135`, Goa `226`, Puducherry `275` warm nights/yr). Meanwhile, state anticipated electricity shortfall barely correlates with actual regional energy-not-supplied (`ρ = 0.142`) and is near-orthogonal to the composite (`ρ = 0.036`)—confirming that system-level grid adequacy cannot substitute for direct household cooling-access metrics.

---

## 4. Policy Recommendations for Heat Action Plan Planners

Conditional on local verification and descriptive scope, five practical levers stand out for state and district Heat Action Plans (HAPs):

1. **Embed gender- and work-sensitive indicators inside Heat Action Plans:** Move beyond mortality-only heat alerts by tracking district shares of women in agriculture, construction, and unpaid family work alongside daytime and overnight temperature triggers—prioritising high-co-occurrence clusters in Jharkhand, Rajasthan, Bihar, and Uttar Pradesh.
2. **Shift MGNREGA work schedules and protect timely wage payments during peak heat:** With women contributing **58.15%** of MGNREGA person-days (`C016`), formalising early-morning work hours, mandatory shaded rest and drinking water at worksites, and on-time wage disbursement during April–June protects livelihoods without penalising attendance.
3. **Target passive cooling (cool roofs, shaded hubs, community rest spaces) to rural and unpaid-worker districts:** Because **42–51%** of employed women in Jharkhand, Madhya Pradesh, and Rajasthan are unpaid family helpers—and women nationally perform **289 min/day** of domestic chores (`C007`)—workplace-only employer mandates miss most exposed women. Subsidised cool roofs and village-level cooling shelters reach both home and farm spaces.
4. **Integrate overnight heat triggers (`Tmin`) into urban and rural power-reliability planning:** Where warm nights exceed 100+ nights/year (Bihar, Uttar Pradesh, Rajasthan, Gujarat, West Bengal, coastal UTs), minimising evening and overnight distribution feeder outages supports sleep recovery and domestic work safety.
5. **Close the household cooling-data gap and pilot parametric heat protection:** Pair future PLFS rounds with district-level cooling-appliance ownership and electricity-quality data (e.g., NFHS/household surveys) to replace macro grid proxies, and expand index-based parametric heat insurance to informal and self-employed women workers.

---

## 5. Honest Scope, Limitations & Methodological Caveats

- **Descriptive, not causal:** Input periods are unmatched (climate 2015–2025, PLFS 2025, CEA state CSV 2020–2023). The index identifies co-occurrence for planning triage and does not establish causal impacts of heat on labour supply, health, or wages.
- **Proxy definitions:** Heat-index days pair daily `Tmax` with daily-mean `RH2M` (upper-bound afternoon proxy); warm nights use a fixed `Tmin ≥ 25°C` sensitivity threshold rather than a 1991–2020 IMD local anomaly baseline; outdoor-work and unpaid-helper shares overlap (`r = 0.70`), so both baseline (Spec A) and climate-only (Spec B) ranks are reported side by side.
- **Adaptive capacity & coverage:** The local CEA state CSV's exact original file/units remain `to_be_confirmed`, and Jammu & Kashmir, Ladakh, and Andaman & Nicobar Islands are excluded from the 33-state composite rather than silently imputed. PLFS design-based RSE comparison against MoSPI Appendix B remains open.

---

## 6. Verified Claims & Source Trace

| Claim ID | Indicator | Value | Primary Source |
|---|---|---|---|
| `C001`, `C002`, `C005` | Female LFPR 15+ usual status 2025 (All-India / Rural / Urban) | 40.0% / 45.9% / 27.7% | MoSPI PLFS Annual Report 2025 |
| `C006` | Rural female LFPR 15+ CWS (Sep 2026) | 38.9% | MoSPI PLFS Monthly Press Note, Sep 2026 |
| `C007`, `C011` | Unpaid domestic work (age 6+, TUS 2024): minutes/day & participation | 289 vs 88 min; 81.5% vs 27.1% | MoSPI Time Use Survey 2024 Press Release & Statement 6.1 |
| `C008`, `C009` | Female LFPR 15+ usual status 2019–20 baseline (All-India / Rural) | 30.0% / 33.0% | MoSPI PLFS Annual Report 2019–20 |
| `C013` | Potential labour hours lost to heat in India (2024) | 247 billion hours | Lancet Countdown on Health and Climate Change |
| `C016` | Women's share of MGNREGA person-days (FY 2024–25) | 58.15% | PIB / Ministry of Rural Development |
| `C017` | All-India peak electricity demand (21 May 2026) | 270.82 GW | Grid-India / CEA |
