# Project TODO & Publishing Playbook

Actionable checklist for **Where Heat Meets Women's Work** — covering local raw-data hydration, public web deployment, research publishing, LinkedIn/social rollout, and deferred Phase 2/3 milestones.

---

## 1. Local Raw-Data Hydration (On Machine with `data/raw/`)

- [ ] Run the full local raw-data pipeline so live Grid-India hinge scatter plots, MGNREGA seasonality, and state CWS LFPR hydrate automatically into `web/public/data/snapshot.json`:
  ```bash
  make grid-build
  make mgnrega-seasonality
  make snapshot
  make manifest
  make check-claims
  make test-slow
  ```
- [ ] Re-verify frontend build after hydrating `snapshot.json`:
  ```bash
  make web-lint && make web-test && make web-build
  ```
- [ ] *(Optional — do not block launch)* Confirm original CEA state CSV provenance/units, normalize `"Andaman- Nicobar"` join if valid, and compare PLFS RSEs against MoSPI Appendix B if obtained.

---

## 2. Deploy the Live Interactive Web Story (Free Static Hosting)

`web/next.config.mjs` is configured with `output: "export"` (`web/out/`).

- [ ] Push latest changes to GitHub (`main` branch) after verifying `git status` and `git diff --staged` (confirm zero `data/`, `*.duckdb`, or `CPERV1`/`CHHV1` files are staged).
- [ ] Deploy `web/out/` to **Cloudflare Pages** (recommended — free unlimited bandwidth & clean URLs) or **Vercel / Netlify**:
  - Build command: `cd web && npm ci && npm run build`
  - Output directory: `web/out`
  - Node version: `20`
- [ ] Smoke-test all 3 live routes (`/`, `/state`, `/grid`) on desktop and mobile in both light and dark themes.
- [ ] Update root `README.md` with the live URL and current project status.

---

## 3. Finalize & Export the 2-Page Policy Brief

- [ ] Review [docs/brief/policy_brief.md](docs/brief/policy_brief.md) and add your name, affiliation, and live dashboard URL.
- [ ] Open [docs/brief/policy_brief.html](docs/brief/policy_brief.html) in Chrome → **Print (`Cmd+P`) → Save as PDF** (`A4`, Background graphics ON, Margins: None) to generate `docs/brief/Where_Heat_Meets_Womens_Work_Policy_Brief.pdf`.
- [ ] Double-check that it fits cleanly onto **2 pages** with zero clipped tables or orphan lines.

---

## 4. Publish the Research & Mint a Citable DOI

### Academic & Open-Science Archiving
- [ ] Tag a public release on GitHub (`git tag v1.0-public && git push --tags`) after running the final hygiene scan (`.venv/bin/pre-commit run --all-files`).
- [ ] Connect GitHub to **Zenodo** (`zenodo.org`) to mint a **free permanent DOI** for the code, aggregate snapshot, and 2-page policy brief PDF. Add the DOI badge to `README.md`, CV, and LinkedIn.

### Indian Policy & Data-Journalism Venues (Pitch 1,000–1,500 Word Companion Essay)
- [ ] **Ideas for India** (`ideasforindia.in`) — Best fit for economics & policy rigor.
  - Format: 800–1,500 words + full references + short CV.
  - Submit via email: `submissions@ideasforindia.in` (include live atlas URL + disclosure of exclusive submission).
- [ ] **India Development Review (IDR)** (`idronline.org`) — Best fit for climate/gender practitioners and NGOs.
  - Format: accessible essay / multimedia feature with hyperlinked primary sources and practical HAP takeaways.
- [ ] **Data For India** (`dataforindia.com`) & **IndiaSpend** (`indiaspend.com`) — Pitch as a public-data visual story linking to the interactive atlas.
- [ ] **The India Forum** (`theindiaforum.in`) *(optional long-form, 1,500–2,500 words)* — Requires Chicago author-date citations, Excel raw chart data, and **strictly human-written prose** (no AI drafting).

### Data Visualization Showcases & Student Awards
- [ ] **Information is Beautiful Awards — Student Category** (`informationisbeautifulawards.com`) — Submit the live interactive story URL + clean desktop/mobile screenshots.
- [ ] **VizChitra** (`vizchitra.com`) — Submit for community showcase or lightning talk (India's data-viz community).
- [ ] **Nightingale** (`nightingaledvs.com`, Data Visualization Society) — Pitch a short behind-the-scenes piece on designing scrollytelling and visualising ranking uncertainty.

---

## 5. Social Media Launch Playbook (LinkedIn & X)

### Assets to Prepare First
- [ ] **Option A (Highest reach):** Record a **25–35 second silent-friendly screen recording** (16:9 or 1:1) showing:
  1. Blended hero masthead scrolling into the 4-chapter scrollytelling.
  2. Hovering Bihar / Rajasthan / Jharkhand on the scatter plots.
  3. Clicking states on the India atlas + switching sensitivity specs in State Explorer as rows glide into new ranks.
- [ ] **Option B (High save/share rate):** Export a **6-slide PDF Carousel** for LinkedIn:
  - *Slide 1:* Hero artwork + **"Where Heat Meets Women's Work in India"**
  - *Slide 2:* Headline numbers (`40.0%` women's LFPR · `289 vs 88 min/day` unpaid domestic work)
  - *Slide 3:* The `r = 0.70` Outdoor vs. Unpaid Work scatter
  - *Slide 4:* Top 4 stable states (`Jharkhand, Rajasthan, Bihar, UP`) with 90% rank intervals
  - *Slide 5:* State contrast (`Jharkhand #1` vs `Delhi #28` or `Kerala #22`)
  - *Slide 6:* *"Explore all 33 states & 326 districts"* + live link

### Ready-to-Adapt LinkedIn Post Draft

> India's female labour force participation reached **40.0%** in 2025.
>
> But most of that work is concentrated in outdoor farming, construction, and unpaid family labour—at the exact moment daytime heat danger and warm nights are intensifying.
>
> For my research project, I combined **11 years of NASA satellite weather data** (21.6M grid cell-days), **India's 2025 PLFS labour microdata**, **Time Use Survey 2024**, and **power-grid records** to build an interactive atlas: **Where Heat Meets Women's Work**.
>
> **3 things that stood out in the data:**
>
> 1. **Four states sit at the top under almost every weighting test.** Across 1,000 weight combinations, **Jharkhand, Rajasthan, Bihar, and Uttar Pradesh** stay in the highest quartile 94–100% of the time—overlapping 136–179 danger-heat days/year with 74–84% outdoor female employment.
> 2. **Outdoor work and unpaid family work move together (`r = 0.70`).** The states where women work outdoors most are largely the same states where they work as unpaid family helpers without formal wages or heat protections.
> 3. **Heat doesn't stop at sunset—and neither does the workload.** Nationally, women spend **289 min/day** on unpaid domestic work vs. **88 min/day** for men (TUS 2024). In states like Bihar (144 warm nights/yr) and Uttar Pradesh (135 warm nights/yr), warm nights (`≥ 25°C`) narrow overnight recovery.
>
> **What I refused to hide:**
> Composite indices can mislead if you pretend every proxy is perfect. State electricity shortfall is a weak proxy for household cooling (`ρ = 0.142` vs. regional actuals), and outdoor/unpaid work overlap. Instead of burying those caveats in a footnote, the site lets you toggle alternative specifications, inspect 90% rank intervals, and trace every external number to its primary source.
>
> *(All findings are descriptive co-occurrence, not causal claims—built as an open DuckDB + dbt + Next.js pipeline, keeping restricted PLFS microdata strictly private.)*
>
> Explore your state here: **[Live Link]**
> Open-source pipeline & 2-page policy brief: **[GitHub / Zenodo Link]**
>
> I'd love feedback from anyone working on Heat Action Plans, gender & labour economics, or public-data engineering in India.
>
> `#DataVisualization` `#ClimateChange` `#IndiaData` `#PublicPolicy` `#DataEngineering` `#WomensWork`

### Rollout Cadence
- [ ] **Day 1:** Deploy live site + record 30-second video clip or export 6-slide PDF carousel.
- [ ] **Day 2 (Tue–Thu morning IST):** Publish LinkedIn post (put live link + GitHub link in first comment or end of post) + post a concise 4-post thread on X/Twitter.
- [ ] **Day 4–5:** Cut GitHub `v1.0-public` release → mint Zenodo DOI → pin both live site and DOI to LinkedIn Featured section.
- [ ] **Week 2:** Email pitch + 2-page brief to **Ideas for India** or **IDR**.

---

## 6. Deferred Phases (Snowflake & Final Thesis)

### Phase 2 — Snowflake Port (Start 30-Day Trial Only When Ready)
- [ ] Sign up for **Snowflake Standard** trial (AWS Mumbai if available); generate RSA key pair outside the repo (`~/.snowflake/heat_rsa_key.p8`).
- [ ] Implement `snowflake/bootstrap.sql` (X-Small warehouse, `AUTO_SUSPEND=60`, 150-credit resource monitor) and Makefile targets (`sf-bootstrap`, `sf-load`, `sf-build`, `sf-parity`, `sf-rebuild`).
- [ ] Verify DuckDB ↔ Snowflake parity within `1e-6`, log credits in `docs/cost_log.csv`, suspend warehouse immediately, and tag `v0.2-snowflake-parity`.

### Phase 3 — Thesis Completion & Public Repo Hygiene
- [ ] Fill `[AUTHOR]`, Abstract, and §8.2 `[PENDING]` empirical sections in [docs/thesis_outline.md](docs/thesis_outline.md) strictly from verified marts and verified claims.
- [ ] Run final repo hygiene audit before switching GitHub repo from Private to Public:
  ```bash
  .venv/bin/pre-commit run --all-files
  git log -p | grep -iE "password|secret|BEGIN PRIVATE|CPERV1|CHHV1"
  ```
