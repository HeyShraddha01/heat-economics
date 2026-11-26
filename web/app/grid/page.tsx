"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import Nav from "@/components/Nav";
import { DualHeatChart, TrendChart } from "@/components/charts";
import GridThresholdChart from "@/components/GridThresholdChart";
import ClaimChip from "@/components/ClaimChip";
import { AnimatedHeightBar, Reveal, SegmentedPillToggle } from "@/components/MotionPrimitives";
import {
  formatNormalized,
  formatScore,
  loadSnapshot,
  meanHeatDays,
  meanWarmNights,
  type Snapshot,
} from "@/lib/data";
import { InfoButton, SourceLink } from "@/components/ResearchSources";
import { notifyStateParamChange } from "@/lib/url";

export default function HeatAndGrid() {
  const [snap, setSnap] = useState<Snapshot | null>(null);
  const [requested, setRequested] = useState("");
  const [chartMode, setChartMode] = useState<"split" | "combined">("combined");

  useEffect(() => {
    const sync = () =>
      setRequested(new URLSearchParams(window.location.search).get("state") ?? "");
    sync();
    window.addEventListener("popstate", sync);
    return () => window.removeEventListener("popstate", sync);
  }, []);

  useEffect(() => {
    loadSnapshot().then(setSnap).catch(console.error);
  }, []);

  const states = useMemo(() => snap?.states ?? [], [snap]);
  const state = states.find((s) => s.name === requested) ?? states[0];

  const choose = (name: string) => {
    const u = new URL(window.location.href);
    u.searchParams.set("state", name);
    window.history.pushState({}, "", u);
    notifyStateParamChange();
    setRequested(name);
  };

  // Rank states by adaptive_capacity descending (1 = highest grid adequacy)
  const adequacyRanked = useMemo(
    () =>
      [...states].sort((a, b) => {
        if (b.adaptive_capacity !== a.adaptive_capacity) {
          return b.adaptive_capacity - a.adaptive_capacity;
        }
        return a.name.localeCompare(b.name);
      }),
    [states]
  );

  // Ascending order for the horizontal left (low) -> right (high) comparison strip
  const adequacyAscending = useMemo(
    () => [...adequacyRanked].reverse(),
    [adequacyRanked]
  );

  const adequacyRank = state
    ? adequacyRanked.findIndex((s) => s.code === state.code) + 1
    : null;

  const shortfallRisk = state != null ? 1 - state.adaptive_capacity : null;
  const avgHeat = state ? meanHeatDays(state) : null;
  const heatTier = avgHeat == null ? "warm" : avgHeat >= 125 ? "intense" : avgHeat >= 50 ? "warm" : "cool";

  const topNightStates = useMemo(
    () =>
      [...states]
        .map((s) => ({ state: s, nights: meanWarmNights(s) ?? 0 }))
        .sort((a, b) => b.nights - a.nights)
        .slice(0, 4),
    [states],
  );

  return (
    <>
      <Nav />
      <main className="container page editorial-page">
        <section className="page-heading editorial-subpage-hero" data-heat-tier={heatTier}>
          <div>
            <nav className="editorial-breadcrumb" aria-label="Breadcrumb">
              <Link href={state ? `/?state=${encodeURIComponent(state.name)}#atlas` : "/"}>
                Story &amp; Atlas
              </Link>
              <span aria-hidden="true">›</span>
              <span>Heat &amp; Grid · {state?.name ?? "India"}</span>
            </nav>
            <div className="eyebrow">
              Climate &amp; power system evidence · Module A
            </div>
            <h1>Heat patterns &amp; grid adequacy</h1>
            <p>
              {state
                ? `${state.name} averages ${Math.round(meanHeatDays(state) ?? 0)} danger-heat days and ${Math.round(meanWarmNights(state) ?? 0)} warm nights per year (2015–2025) and ranks #${adequacyRank ?? "—"} of ${states.length} on reported state grid adequacy.`
                : "Annual heat indicators and provisional electricity-grid context."}
            </p>
          </div>
          <label className="state-picker">
            <span>Selected state</span>
            <select
              className="control"
              value={state?.name ?? ""}
              onChange={(e) => choose(e.target.value)}
            >
              {states.map((s) => (
                <option key={s.code} value={s.name}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
        </section>

        <section className="grid-story-strip" aria-label="Why warm nights and grid adequacy matter">
          <article className="grid-story-card">
            <span className="story-beat-kicker">01 · The overnight recovery squeeze</span>
            <h3>Warm nights linger after outdoor shifts end</h3>
            <p>
              Minimum temperatures at or above 25°C narrow overnight rest—compounded by
              women’s 289 vs. 88 min/day unpaid domestic workload{" "}
              <ClaimChip claimId="C007" claims={snap?.claims} />. Inspect India’s most
              warm-night-exposed states:
            </p>
            {topNightStates.length > 0 && (
              <div className="quick-contrast-pills">
                {topNightStates.map(({ state: s, nights }) => (
                  <button
                    key={s.code}
                    type="button"
                    className={state?.code === s.code ? "is-selected" : ""}
                    onClick={() => choose(s.name)}
                  >
                    {s.name} · {Math.round(nights)} nights/yr
                  </button>
                ))}
              </div>
            )}
          </article>

          <article className="grid-story-card">
            <span className="story-beat-kicker">02 · National summer peak strain</span>
            <h3>270.82 GW peak demand on 21 May 2026</h3>
            <p>
              India’s electricity grid hit a record 270.82 GW during May 2026 heatwaves{" "}
              <ClaimChip claimId="C017" claims={snap?.claims} />. Keeping fans and coolers
              running during warm nights depends on both generation and local feeder quality.
            </p>
          </article>

          <article className="grid-story-card">
            <span className="story-beat-kicker">03 · What state grid data can &amp; can’t show</span>
            <h3>Macro adequacy ≠ household cooling (ρ = 0.142)</h3>
            <p>
              State anticipated energy shortfall (CEA 2020–2023) barely correlates with
              actual regional energy-not-supplied (ρ = 0.142). We retain it transparently
              as a provisional macro proxy—never as a measure of household AC or fan access.
            </p>
          </article>
        </section>

        <section className="heat-summary">
          <div>
            <span>Geography</span>
            <strong>{state?.name ?? "—"}</strong>
          </div>
          <div>
            <span>Climate period</span>
            <strong>
              {state?.heat_trend[0]?.year ?? "—"}–
              {state?.heat_trend.at(-1)?.year ?? "—"}
            </strong>
          </div>
          <div>
            <span>Climate source</span>
            <strong>
              NASA POWER{" "}
              <InfoButton
                sourceId="nasa-power"
                label="Read NASA POWER source and processing details"
              />
            </strong>
          </div>
          <div>
            <span>CEA grid adequacy proxy</span>
            <strong>
              {state ? formatNormalized(state.adaptive_capacity) : "—"}{" "}
              <InfoButton
                sourceId="cea"
                label="Read CEA electricity adequacy source and limits"
              />
            </strong>
          </div>
        </section>

        <section className="section-intro section-intro-with-toggle">
          <div>
            <div className="eyebrow">01 · Climate record</div>
            <h2>Annual heat trends</h2>
          </div>
          <SegmentedPillToggle
            options={[
              { id: "split", label: "Separate charts" },
              { id: "combined", label: "Combined day vs. night" },
            ]}
            value={chartMode}
            onChange={setChartMode}
            layoutId="grid-chart-mode-pill"
            ariaLabel="Climate chart display mode"
          />
        </section>

        {chartMode === "combined" ? (
          <section className="trend-combined-wrap heat-trends">
            <article className="chart-panel">
              <div className="panel-heading">
                <div>
                  <h3>Daytime heat danger vs. warm nights</h3>
                  <p>Shared annual scale · 2015–2025 for {state?.name ?? "selected state"}</p>
                </div>
                <span className="chart-unit">SHARED SCALE</span>
              </div>
              {state && <DualHeatChart points={state.heat_trend} stateName={state.name} />}
            </article>
          </section>
        ) : (
        <section className="trend-grid heat-trends">
          <article className="chart-panel">
            <div className="panel-heading">
              <div>
                <h3 className="chart-title-with-info">
                  Danger-threshold days{" "}
                  <InfoButton
                    sourceId="nasa-power"
                    label="Read heat-index definition and source"
                  />
                </h3>
                <p>Heat index ≥ 41°C · days per year</p>
              </div>
              <span className="chart-unit">DAYS / YEAR</span>
            </div>
            {state && (
              <TrendChart points={state.heat_trend} metric="heat_days" unit="days" />
            )}
          </article>
          <article className="chart-panel">
            <div className="panel-heading">
              <div>
                <h3 className="chart-title-with-info">
                  Warm-night sensitivity{" "}
                  <InfoButton
                    sourceId="warm-night-threshold"
                    label="Read why the 25°C threshold is used"
                  />
                </h3>
                <p>Minimum temperature ≥ 25°C · nights per year</p>
              </div>
              <span className="chart-unit">NIGHTS / YEAR</span>
            </div>
            {state && (
              <TrendChart
                points={state.heat_trend}
                metric="warm_nights"
                unit="nights"
              />
            )}
          </article>
        </section>
        )}

        <section className="section-intro">
          <div>
            <div className="eyebrow">
              02 · Grid adequacy &amp; demand sensitivity
            </div>
            <h2>Power system context</h2>
          </div>
          <p>
            State-level CEA electricity adequacy alongside national peak demand
            and demand–temperature modeling. Grid adequacy is a provisional
            macro proxy and does not establish household cooling access.
          </p>
        </section>

        <Reveal>
          <section className="grid-adequacy-grid">
          <article className="grid-adequacy-card">
            <div className="grid-adequacy-head">
              <div>
                <div className="eyebrow">CEA state adequacy proxy</div>
                <h3 className="compact-section-title">
                  {state?.name ?? "Selected state"} · Grid adequacy{" "}
                  <InfoButton
                    sourceId="adaptive-capacity"
                    label="Read adaptive capacity electricity-adequacy proxy assumptions"
                  />
                </h3>
              </div>
              <span className="provisional-badge">Provisional proxy</span>
            </div>

            <div className="grid-adequacy-stats">
              <div>
                <small>Grid adequacy proxy</small>
                <strong title={state ? `Exact: ${formatNormalized(state.adaptive_capacity)}` : undefined}>
                  {state ? formatScore(state.adaptive_capacity) : "—"}
                </strong>
                <span>Higher = lower reported energy shortfall</span>
              </div>
              <div>
                <small>Shortfall risk term</small>
                <strong title={shortfallRisk != null ? `Exact: ${formatNormalized(shortfallRisk)}` : undefined}>
                  {shortfallRisk != null ? formatScore(shortfallRisk) : "—"}
                </strong>
                <span>Entered as (1 − adequacy) in composite</span>
              </div>
              <div>
                <small>Adequacy rank</small>
                <strong>
                  {adequacyRank != null && states.length
                    ? `#${adequacyRank} / ${states.length}`
                    : "—"}
                </strong>
                <span>1 = strongest adequacy across 33 states</span>
              </div>
            </div>

            {adequacyAscending.length > 0 && (
              <div className="grid-rank-block">
                <div className="grid-rank-header">
                  <span>Position across all {adequacyAscending.length} states</span>
                  <small>Click any bar to inspect that state</small>
                </div>
                <div
                  className="grid-rank-strip"
                  role="list"
                  aria-label={`Grid adequacy comparison across ${adequacyAscending.length} states`}
                  style={{
                    gridTemplateColumns: `repeat(${adequacyAscending.length}, minmax(0, 1fr))`,
                  }}
                >
                  {adequacyAscending.map((s) => {
                    const isSelected = state?.code === s.code;
                    return (
                      <button
                        key={s.code}
                        type="button"
                        role="listitem"
                        className={`grid-rank-bar ${isSelected ? "is-selected" : ""}`}
                        onClick={() => choose(s.name)}
                        title={`${s.name}: AC ${formatNormalized(s.adaptive_capacity)} (shortfall risk ${formatNormalized(1 - s.adaptive_capacity)})`}
                        aria-label={`${s.name}: grid adequacy ${formatNormalized(s.adaptive_capacity)}${isSelected ? ", selected" : ""}`}
                      >
                        <AnimatedHeightBar ratio={s.adaptive_capacity} />
                      </button>
                    );
                  })}
                </div>
                <div className="grid-rank-scale">
                  <span>
                    Lowest ({adequacyAscending[0]?.name} ·{" "}
                    {formatNormalized(adequacyAscending[0]?.adaptive_capacity ?? 0)})
                  </span>
                  <span>
                    Highest ({adequacyAscending.at(-1)?.name} ·{" "}
                    {formatNormalized(
                      adequacyAscending.at(-1)?.adaptive_capacity ?? 1
                    )}
                    )
                  </span>
                </div>
              </div>
            )}
          </article>

          <article className="grid-peak-card">
            <div className="eyebrow">National system context</div>
            <h3>All-India peak power demand</h3>
            <div className="grid-peak-figure">
              <strong>270.82 GW</strong>
              <span>Recorded 21 May 2026</span>
            </div>
            <div className="grid-peak-claim">
              <ClaimChip claimId="C017" claims={snap?.claims} />
            </div>
            <p>
              All-India peak demand provides national context for summer power
              system strain. State CEA monthly energy adequacy is a separate
              series and does not measure distribution feeder outages, voltage
              quality, or household cooling access.
            </p>
            <div className="grid-peak-links">
              <SourceLink sourceId="cea" label="CEA series limits" />
              <SourceLink sourceId="grid-india" label="Grid-India reports" />
            </div>
          </article>
        </section>
        </Reveal>

        <Reveal delay={0.06}>
          <GridThresholdChart
            gridAnalysis={snap?.grid_analysis}
            selectedStateName={state?.name}
          />
        </Reveal>
      </main>
    </>
  );
}
