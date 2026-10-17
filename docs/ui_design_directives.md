# UI Design Directives: Heat & Women's Work Dashboard

The rules behind the three-screen design (Overview → State profile → Heat & grid). Use them to build the Next.js app (`web/`) and to judge any new screen. Reference designs: the "Heat & Women's Work Dashboard" canvas (claude.ai artifact).

## 1. Brief
- **Audience:**
  - Heat action plan planners and women's worker organisations (non-technical, time-poor).
  - Researchers.
  - Portfolio reviewers.
- **Goals:** usability first; easy reading; gorgeous charts; click-to-dig from India to state to district; rich colour and gradients that carry meaning.
- **Design lens:** *Refactoring UI* (Steve Schoger):
  - Hierarchy through weight and colour, not size alone.
  - Generous spacing.
  - Soft layered shadows instead of borders.
  - Tinted greys.
  - A limited palette applied consistently.
- **Stack constraint:** React/Next.js, never Streamlit. Charts use Vega-Lite (react-vega) or hand-built SVG; maps use MapLibre GL.

## 2. Principles
1. **Answer first, detail on demand.** Every screen opens with one question as its headline ("Where does heat meet women's work hardest?"), then the visual answer, then the drill-down.
2. **Click-to-dig is the main navigation.** Map tile or ranking row → side panel → state profile → district row expands inline. Each level keeps the context of the one above: breadcrumbs, and the selected item highlighted.
3. **Selection is shared.** Clicking a state anywhere (map, ranking, mini chart) updates every linked view.
4. **Honesty is part of the UI, not a footnote:**
   - Show the measurement basis (usual vs weekly status).
   - Show sample quality.
   - Show source/claim IDs.
   - Label illustrative or modelled data.
   - Describe association, never causation.
5. **One meaning per colour.** Heat intensity always uses the heat ramp; the three components always use their own three colours.
6. **Gradients must mean something:** intensity (heat ramp, area fills), time of day (night-indigo headers on the grid screen), or emphasis (the primary call to action). No decorative washes elsewhere.

## 3. Colour tokens
| Token | Hex | Use |
|---|---|---|
| `ink` | `#172033` | Primary text, overall-index marks |
| `ink-2` | `#3A4256` / `#4A5266` | Body copy |
| `muted` | `#5C6478` | Captions, axis labels (≥ 4.5:1 on white) |
| `line` | `#E6E8EE` / `#F0F1F5` | Dividers, gridlines |
| `ground` | `#F4F5F8` | Page background (cool-tinted grey) |
| `card` | `#FFFFFF` | Cards |
| `accent` | `#3B4BD8 → #6A3FD1` | Links and the primary CTA gradient |
| `focus` | `#6C7BFF` | 3 px focus ring |

**Heat ramp** (sequential, light to dark; the lightness steps are what make it colour-blind safe):
`#FFF4DA → #FFDDA1 → #FDB46A → #F58A4B → #E0583A → #B53344 → #7A1F48`
- Interpolate in RGB for continuous values.
- Tile text is white at ≥ 72 on a 0–100 scale, else `ink`.

**Component colours** (they differ in lightness as well as hue):
- Exposure `#EA6A3A` (gradient `#FDB46A → #E8603C`)
- Sensitivity `#7B5BE0` (gradient `#B7A3F5 → #6A47D6`)
- Low adaptive capacity `#127C85` (gradient `#7FD0CC → #0F6E77`)

**Work-status colours** (stacked bars):
- Own-account `#FDB46A`
- Unpaid helper `#E0583A`
- Casual `#7A1F48`
- Regular `#4F5FE0`

**Quality flags:**
- Reliable `#1F9D6B`
- Caution (RSE 15–25%) `#E2A21B`
- Suppressed: hatched pattern `repeating-linear-gradient(45deg, #D7DBE5 0 3px, #FFF 3px 6px)` with a text label. Never a number, never 0.

**Chips:**
- Claim / unverified: bg `#FFF1D6`, text `#7A4B00`.
- Illustrative data: bg `#FFE3A3`, text `#5A3A00`.
- Rank: bg `#F1EEFF`, text `#3F2E9E`.

**Header gradients:**
- Overview (day heat): `linear-gradient(120deg, #140F2E, #2E1747 38%, #6A1F45 70%, #B4472F)`.
- Grid (night): `linear-gradient(160deg, #0B1230, #1C1D52 45%, #3B1B57 80%, #5A1F4E)`.
- State hero (warm, light): `linear-gradient(135deg, #FFF3E2, #FFE1D2 55%, #F7D4E4)`.

## 4. Typography
- **Typeface:** Plus Jakarta Sans (400–800), one family throughout. `font-variant-numeric: tabular-nums` on every number.
- **Scale:**
  - H1 40–44 / 800 / −0.02em.
  - Card title 20 / 800.
  - KPI value 32–36 / 800.
  - Body 14–17 / 1.5–1.6.
  - Caption 12–13.
  - Eyebrow 12–13 / 700 uppercase, letter-spacing 0.08em.
- **Hierarchy comes from weight and colour** (ink vs muted) before size. Never set body text in grey lighter than `muted`.

## 5. Layout and surfaces
- **Container:** fluid, `max-width: 1360px`, 32 px gutters (16 px on phones).
- **Header overlap:** the hero header extends about 60 px under the first row of cards (negative top margin), which ties the header and content together.
- **Cards:**
  - White, radius 18–20 px, padding 28 px.
  - Two-layer shadow `0 1px 2px rgba(23,32,51,.06), 0 8px 24px rgba(23,32,51,.08)`. No borders on primary cards.
  - Secondary explainer cards use a 1 px `line` border and no shadow.
- **Grids:**
  - Headline figures: `repeat(auto-fit, minmax(240px, 1fr))`.
  - Main + side panel: a wrapping flex row (`flex: 999 1 600px` / `flex: 1 1 340px`), so the panel stacks below on narrow screens.
- **Spacing:** 24 px between sections, 16 px between related cards, 6–14 px inside a component.
- **Wide content:** tables and the tile map scroll inside an `overflow-x: auto` box; the page never scrolls sideways.

## 6. Components
- **Segmented control:**
  - On the dark header: a translucent track `rgba(255,255,255,.1)`.
  - The selected segment is a white pill with dark text and a soft shadow.
  - 44 px tall; `aria-pressed`.
- **KPI card:**
  - Label (muted) → value (huge, tabular) → context line → footer with a mini visual (stacked bar) and a source chip.
- **Score ring:**
  - A conic-gradient ring coloured from the heat ramp, white centre, value plus "of 100".
  - Sits next to a sentence about rank stability.
- **Component bars:**
  - Label with a colour swatch, value on the right, then an 8 px rounded gradient bar and a one-line definition below.
- **Callout box:** a tinted panel (`#F6F7FA` or `#F1EEFF`) with a bold lead-in sentence and a plain follow-on. Used for interpretation and caveats.
- **Primary CTA:**
  - Accent gradient, 48 px tall, radius 14, coloured shadow `0 6px 16px rgba(59,75,216,.35)`, trailing arrow.
- **Breadcrumb:** India › State › District. Every level except the current one is a link.

## 7. Charts
- **General:**
  - Titles are statements or questions ("Heat days are becoming more common"), not variable names.
  - The subtitle gives the definition and unit.
  - Gridlines are horizontal only, in `#EEF0F5`. No chart borders.
  - Axis labels are 12 px, muted.
  - Label data directly where possible instead of relying on a legend.
  - Highlight the latest point with a larger marker and a dark callout bubble.
  - Show the trend as a dashed line, with the slope as text ("+1.4 days per year").
- **Specific charts:**
  - **Tile map (national):**
    - One rounded 60 px square per state, arranged roughly by geography, filled from the heat ramp.
    - Code and score on each tile. Hover lifts the tile 2 px.
    - The selected tile gets a double ring (white then ink).
    - Labelled "not to geographic scale". District level uses a MapLibre choropleth with the same ramp.
  - **Ranking dot plot:** per row, an overall bar (ink gradient) plus three component dots on a 0–100 axis. The whole row is a button.
  - **Area/line chart:** a gradient stroke along the line plus a fading vertical gradient fill. Heat palette for days, indigo for nights.
  - **Rank-stability bars:** horizontal bars giving the share of the 1,000 weight draws at each rank.
  - **100% stacked bars:** usual status vs weekly status, stacked one above the other so the difference reads at a glance. Percentages printed inside each segment.
  - **Monthly columns:** rounded columns with peak-heat months in the heat gradient and the rest in violet, plus a shaded labelled band ("PEAK HEAT").
  - **Scatter with threshold model:**
    - Dots coloured by temperature on the heat ramp.
    - The fitted hinge line in ink.
    - A dashed vertical τ marker with a label pill.
    - The region above τ lightly shaded.
    - KPI chips for τ and the slope.
  - **Small multiples:** sparkline cards with an area fill, an end-point marker and a delta chip. Each card links to the state profile.

## 8. Interaction and click-to-dig
- **Selection:** map tile, ranking row and mini chart all set one shared `selectedState`. The side panel updates in place, with no page jump.
- **Toggles:** index dimension (Overall / Exposure / Sensitivity / Adaptive capacity) recolours the map and retitles it. Basis (usual vs weekly) swaps the headline figures and every PLFS figure.
- **Drill levels:**
  - The panel's "Open state profile" button goes to the state page.
  - District rows expand inline (`aria-expanded`) into components, a heat sparkline and sample-quality notes. The rest of the table stays visible.
- **States:** hover is subtle (a lift or a tint); selected is strong (a ring or a tinted background).
- **Feedback:** 150 ms transitions only; no decorative animation.

## 9. Data-honesty rules in the UI (non-negotiable)
- **Labelled data status:**
  - Every screen shows a data-status chip (Snapshot date; "Illustrative data" until real data loads).
  - Modelled values carry "modelled, illustrative".
- **Basis:** every PLFS figure shows its basis (usual or weekly status).
- **Suppression and flags:**
  - Suppressed cells (n < 100 or RSE > 25%) are hatched with a label and never imputed.
  - Caution flags (RSE 15–25%) show an amber dot and the n.
- **Sources:** every headline figure has a claim ID chip; unverified ones say "Unverified".
- **Geography level:** stated where it applies ("Index at district level · 34 of 38 districts publishable").
- **Wording:** copy says "associated with", "coincides with", "higher in". Never "causes", "drives" or "leads to"; a lint enforces this on `web/src/content/`.

## 10. Accessibility
- **Contrast:** text ≥ 4.5:1 (≥ 3:1 at 24 px+). Check white-on-ramp text at the 72 threshold.
- **Real controls:** use real `<button>` and `<a>` elements, never clickable divs; `aria-pressed` on toggles and `aria-expanded` on rows.
- **Targets:** touch targets ≥ 44 px; a visible focus ring of 3 px `#6C7BFF` with a 2 px offset.
- **Charts:** every chart has `role="img"` and an `aria-label` describing its trend; decorative SVG gets `aria-hidden`.
- **Colour is never the only signal:** flags carry text, and the components differ in lightness.
- **Keyboard:** the map tiles and ranking rows can be reached and activated with the keyboard.

## 11. Responsive behaviour
- **Phone (< 640 px):**
  - The side panel stacks under the map.
  - Headline figures go to a single column.
  - Segmented controls wrap.
  - The tile map and tables scroll inside their own boxes.
- Navigation wraps; there are no sticky or `100vh` sidebars.

## 12. Implementation notes for `web/`
- **Tokens:** define the colours above as CSS custom properties (`--ink`, `--heat-0…6`, `--dim-e/s/a`), with matching TS constants for Vega-Lite configs.
- **Shared config:** one `heatScale(t)` util (RGB interpolation over the ramp) shared by the map, the tiles and the scatter colouring.
- **Gradient SVG defs:** `areaHeat`, `lineHeat`, `areaNight`, `lineNight`, `colHot`, `col`.
- **Components:** `SegmentedControl`, `KpiCard`, `ScoreRing`, `ComponentBar`, `QualityFlag`, `SuppressedCell`, `ClaimChip`, `TileMap`, `RankDotPlot`, `TrendChart`, `StackedShareBar`, `MonthColumns`, `ThresholdScatter`, `SparkCard`.
- **State:** `selectedState`, `dimension`, `basis` live in the URL query (shareable deep links, e.g. `?state=BR&dim=E&basis=cws`).
- **Data:** components read through the typed data layer (`duckdb | snapshot | snowflake`). A suppressed value is a typed `{ suppressed: true, n, rse }`, never `null` or `0`.
