"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import Nav from "@/components/Nav";
import {
  buildStateStory,
  describeState,
  formatNormalized,
  formatRankInterval,
  formatScore,
  loadSnapshot,
  meanHeatDays,
  meanWarmNights,
  type Snapshot,
  type StateRecord,
} from "@/lib/data";
import { DualHeatChart, TrendChart } from "@/components/charts";
import { AnimatedMeter, SegmentedPillToggle, StateSwap } from "@/components/MotionPrimitives";
import { InfoButton } from "@/components/ResearchSources";
import { notifyStateParamChange } from "@/lib/url";

const componentInfo = [
  {
    key: "exposure",
    name: "Exposure",
    color: "var(--dim-e)",
    definition: "Heat conditions combined with women’s outdoor-work share.",
    source: "methodology",
  },
  {
    key: "sensitivity",
    name: "Sensitivity",
    color: "var(--dim-s)",
    definition:
      "Women’s unpaid-helper share, used as a labour sensitivity indicator.",
    source: "labour-indicators",
  },
  {
    key: "adaptive_capacity",
    name: "Adaptive capacity",
    color: "var(--dim-a)",
    definition:
      "Assumes stronger grid adequacy supports coping with heat (state proxy, not household cooling).",
    source: "adaptive-capacity",
  },
] as const;

const formatCapacity = (value: number) => formatScore(value);

export default function StateProfile() {
  const [snap, setSnap] = useState<Snapshot | null>(null);
  const [name, setName] = useState("");
  const [compare, setCompare] = useState<string[]>([]);
  const [compareQuery, setCompareQuery] = useState("");
  const [chartMode, setChartMode] = useState<"split" | "combined">("split");

  useEffect(() => {
    const sync = () =>
      setName(new URLSearchParams(window.location.search).get("state") ?? "");
    sync();
    window.addEventListener("popstate", sync);
    return () => window.removeEventListener("popstate", sync);
  }, []);

  useEffect(() => {
    loadSnapshot()
      .then((data) => {
        setSnap(data);
        const selected =
          new URLSearchParams(window.location.search).get("state") ??
          data.states[0]?.name ??
          "";
        setName(selected);
        setCompare(selected ? [selected] : []);
      })
      .catch(console.error);
  }, []);

  const state = snap?.states.find((s) => s.name === name) ?? snap?.states[0];
  const totalStates = snap?.states.length ?? 33;

  const choose = (value: string) => {
    setName(value);
    const url = new URL(window.location.href);
    url.searchParams.set("state", value);
    window.history.pushState({}, "", url);
    notifyStateParamChange();
    setCompare((current) =>
      current.includes(value) ? current : [...current.slice(-1), value]
    );
  };

  const comparison = useMemo(
    () => snap?.states.filter((s) => compare.includes(s.name)) ?? [],
    [snap, compare]
  );

  const compareRows: { label: string; value: (s: StateRecord) => string }[] = [
    {
      label: "Provisional composite",
      value: (s) => (s.composite != null ? formatScore(s.composite) : "—"),
    },
    { label: "Rank (90% range)", value: (s) => formatRankInterval(s) },
    { label: "Exposure", value: (s) => formatScore(s.exposure) },
    { label: "Sensitivity", value: (s) => formatScore(s.sensitivity) },
    {
      label: "Grid adequacy",
      value: (s) => formatCapacity(s.adaptive_capacity),
    },
    {
      label: "Avg danger-heat days",
      value: (s) => {
        const d = meanHeatDays(s);
        return d != null ? `${Math.round(d)} days/yr` : "—";
      },
    },
    {
      label: "Avg warm nights",
      value: (s) => {
        const n = meanWarmNights(s);
        return n != null ? `${Math.round(n)} nights/yr` : "—";
      },
    },
    {
      label: "Female LFPR",
      value: (s) => (s.lfpr != null ? `${(s.lfpr * 100).toFixed(1)}%` : "—"),
    },
    { label: "Survey precision", value: (s) => s.reliability ?? "—" },
  ];

  const toggleCompare = (value: string) =>
    setCompare((curr) =>
      curr.includes(value)
        ? curr.filter((v) => v !== value)
        : curr.length < 3
          ? [...curr, value]
          : curr
    );

  const compareOptions =
    snap?.states
      .filter((s) => s.name.toLowerCase().includes(compareQuery.toLowerCase()))
      .slice(0, 10) ?? [];

  const lfprCws = state?.lfpr_cws ?? null;
  const hasCws = lfprCws != null;
  const avgHeat = state ? meanHeatDays(state) : null;
  const heatTier = avgHeat == null ? "warm" : avgHeat >= 125 ? "intense" : avgHeat >= 50 ? "warm" : "cool";
  const story = useMemo(
    () => (state && snap?.states.length ? buildStateStory(state, snap.states) : null),
    [state, snap],
  );

  const quickCompare = (peerName: string) => {
    if (!state) return;
    setCompare((curr) => {
      const base = curr.includes(state.name) ? curr : [state.name, ...curr];
      if (base.includes(peerName)) return base;
      return base.length < 3 ? [...base, peerName] : [state.name, base[base.length - 1], peerName];
    });
    document.getElementById("state-compare")?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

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
              <span>{state?.name ?? "State profile"}</span>
            </nav>
            <div className="eyebrow">State research profile · India</div>
            <h1>{state?.name ?? "Select a state"}</h1>
            <p>
              {state
                ? describeState(state, totalStates)
                : "Read the state estimate alongside the provisional composite, sensitivity checks, and climate and labour indicators."}
            </p>
          </div>
          <label className="state-picker">
            <span>Explore a state</span>
            <select
              className="control"
              value={state?.name ?? ""}
              onChange={(e) => choose(e.target.value)}
            >
              {snap?.states.map((s) => (
                <option key={s.code} value={s.name}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
        </section>

        <StateSwap stateKey={state?.code ?? "none"}>
          <section className="profile-summary profile-summary-with-composite">
          <article className="profile-composite-card">
            <div className="profile-composite-head">
              <span className="profile-overline">
                Provisional composite index{" "}
                <InfoButton
                  sourceId="methodology"
                  label="Read composite formula, weighting uncertainty and sensitivity specifications"
                />
              </span>
              <span className="provisional-badge">Provisional</span>
            </div>
            <div className="profile-score-line">
              <strong title={state?.composite != null ? `Exact: ${formatNormalized(state.composite)}` : undefined}>
                {state?.composite != null ? formatScore(state.composite) : "—"}
              </strong>
              <span>
                {state?.rank != null ? `#${state.rank} of ${totalStates}` : "Rank unavailable"}
              </span>
            </div>
            <div className="profile-composite-uncertainty">
              <span>
                Likely rank range (90%):{" "}
                <b>
                  {state?.rank_lo_90 != null && state?.rank_hi_90 != null
                    ? `#${state.rank_lo_90}–${state.rank_hi_90}`
                    : "—"}
                </b>
              </span>
              <span>
                Quartile stability:{" "}
                <b>
                  {state?.quartile_stability != null
                    ? `${(state.quartile_stability * 100).toFixed(0)}%`
                    : "—"}
                </b>
              </span>
            </div>
            <div className="sensitivity-strip">
              <span>
                Climate-only exposure:{" "}
                <b>
                  {state?.spec_b_rank != null ? `#${state.spec_b_rank}` : "—"}
                  {state?.spec_b_composite != null
                    ? ` (${formatScore(state.spec_b_composite)})`
                    : ""}
                </b>
              </span>
              <span className="sensitivity-sep" aria-hidden="true">
                ·
              </span>
              <span>
                Without grid proxy:{" "}
                <b>
                  {state?.no_ac_rank != null ? `#${state.no_ac_rank}` : "—"}
                  {state?.no_ac_composite != null
                    ? ` (${formatScore(state.no_ac_composite)})`
                    : ""}
                </b>
              </span>
            </div>
          </article>

          <article className="profile-summary-item">
            <span className="summary-mark heat-mark">°</span>
            <div>
              <small>Average heat load (2015–2025)</small>
              <strong>
                {state && meanHeatDays(state) != null
                  ? `${Math.round(meanHeatDays(state)!)} days · ${Math.round(meanWarmNights(state) ?? 0)} nights`
                  : "—"}
              </strong>
              <span>
                HI ≥ 41°C days · Tmin ≥ 25°C nights
                {state?.max_annual_tmax_c != null
                  ? ` · Peak annual mean ${state.max_annual_tmax_c.toFixed(1)}°C`
                  : ""}
              </span>
            </div>
          </article>

          <article className="profile-summary-item">
            <span className="summary-mark work-mark">↗</span>
            <div>
              <small>Women’s LFPR</small>
              <strong>
                {state?.lfpr != null ? `${(state.lfpr * 100).toFixed(1)}%` : "—"}
              </strong>
              <span>PLFS state estimate · usual status</span>
            </div>
          </article>
        </section>

        {story && (
          <section className="state-micro-story" aria-label={`Data narrative for ${state?.name}`}>
            <article className="story-beat">
              <span className="story-beat-kicker">01 · What stands out vs. India</span>
              <p>{story.whatStandsOut}</p>
              <div className="median-deltas">
                {story.deltas.map((d) => (
                  <div key={d.label} className={`median-delta-pill is-${d.direction}`}>
                    <small>{d.label}</small>
                    <strong>{d.value}</strong>
                    <span>{d.delta}</span>
                  </div>
                ))}
              </div>
            </article>
            <article className="story-beat">
              <div className="story-beat-head">
                <span className="story-beat-kicker">02 · Ranking confidence</span>
                <span className="provisional-badge">{story.stabilityLabel}</span>
              </div>
              <p>{story.stabilityText}</p>
              {story.suggestedPeers.length > 0 && (
                <div className="quick-contrast-wrap">
                  <small>Compare {state?.name} against a contrasting state:</small>
                  <div className="quick-contrast-pills">
                    {story.suggestedPeers.map((peer) => (
                      <button
                        key={peer.name}
                        type="button"
                        onClick={() => quickCompare(peer.name)}
                      >
                        + {peer.label}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </article>
          </section>
        )}
        </StateSwap>

        <section className="section-intro">
          <div>
            <div className="eyebrow">01 · Index anatomy</div>
            <h2>Three component measures</h2>
          </div>
          <p>
            State-level exposure, sensitivity and adaptive capacity. Descriptive
            co-occurrence measures; they do not establish causal impacts.
          </p>
        </section>

        {state && (
          <div className="score-equation-strip" aria-label="Provisional composite score anatomy">
            <div className="eq-term eq-e">
              <small>Exposure (E)</small>
              <strong>{formatScore(state.exposure)}</strong>
            </div>
            <span className="eq-op" aria-hidden="true">×</span>
            <div className="eq-term eq-s">
              <small>Sensitivity (S)</small>
              <strong>{formatScore(state.sensitivity)}</strong>
            </div>
            <span className="eq-op" aria-hidden="true">×</span>
            <div className="eq-term eq-a">
              <small>Grid shortfall risk (1 − AC)</small>
              <strong>{formatScore(1 - state.adaptive_capacity)}</strong>
            </div>
            <span className="eq-op eq-arrow" aria-hidden="true">→ ∛</span>
            <div className="eq-term eq-result">
              <small>Provisional composite</small>
              <strong>
                {state.composite != null ? formatScore(state.composite) : "—"}
                {state.rank != null ? <em>#{state.rank}</em> : null}
              </strong>
            </div>
          </div>
        )}

        <section className="component-grid">
          {componentInfo.map((info) => {
            const value = state?.[info.key];
            const displayValue =
              value == null
                ? "—"
                : info.key === "adaptive_capacity"
                  ? formatCapacity(value)
                  : formatScore(value);
            const detail =
              info.key === "sensitivity" && state
                ? state.unpaid_helper_share == null
                  ? "Unpaid-helper share · —"
                  : `Unpaid-helper share · ${(state.unpaid_helper_share * 100).toFixed(1)}%${
                      value === 0 ? " · lowest relative score" : ""
                    }`
                : "State-relative score · 0 to 1";
            return (
              <article
                className="component-panel"
                key={info.key}
                style={{ "--component-color": info.color } as React.CSSProperties}
              >
                <div className="component-title">
                  <span className="component-title-label">
                    {info.name}
                    <InfoButton
                      sourceId={info.source}
                      label={`Read ${info.name.toLowerCase()} definition and sources`}
                    />
                  </span>
                  <strong>{displayValue}</strong>
                </div>
                <div className="component-rail">
                  <AnimatedMeter ratio={value ?? 0} />
                </div>
                <p>{info.definition}</p>
                <small>{detail}</small>
              </article>
            );
          })}
        </section>

        <section className="section-intro section-intro-with-toggle">
          <div>
            <div className="eyebrow">02 · Climate record</div>
            <h2 className="compact-section-title">
              Heat through the years{" "}
              <InfoButton
                sourceId="nasa-power"
                label="Read climate source details"
              />
            </h2>
          </div>
          <SegmentedPillToggle
            options={[
              { id: "split", label: "Separate charts" },
              { id: "combined", label: "Combined day vs. night" },
            ]}
            value={chartMode}
            onChange={setChartMode}
            layoutId="state-chart-mode-pill"
            ariaLabel="Climate chart display mode"
          />
        </section>

        {chartMode === "combined" ? (
          <section className="trend-combined-wrap">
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
        <section className="trend-grid">
          <article className="chart-panel">
            <div className="panel-heading">
              <div>
                <h3>Heat-index threshold days</h3>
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
            <div className="eyebrow">03 · Women’s work</div>
            <h2 className="compact-section-title">
              Labour context{" "}
              <InfoButton
                sourceId="labour-indicators"
                label="Read labour indicator definitions and sources"
              />
            </h2>
          </div>
          <p>
            Women’s work indicators for {state?.name ?? "the selected state"}.
          </p>
        </section>

        <section className={`labour-grid ${hasCws ? "has-four" : ""}`}>
          <article>
            <small>Female labour force participation</small>
            <strong>
              {state?.lfpr != null ? `${(state.lfpr * 100).toFixed(1)}%` : "—"}
            </strong>
            <p>Women age 15+ · usual status (ps+ss), PLFS 2025.</p>
          </article>
          {lfprCws != null && (
            <article>
              <small>Current weekly status (CWS) LFPR</small>
              <strong>{`${(lfprCws * 100).toFixed(1)}%`}</strong>
              <p>Women age 15+ · current weekly status (PLFS 2025).</p>
            </article>
          )}
          <article>
            <small>Outdoor-work share</small>
            <strong>
              {state?.outdoor_share != null
                ? `${(state.outdoor_share * 100).toFixed(1)}%`
                : "—"}
            </strong>
            <p>Employed women in selected outdoor-work categories.</p>
          </article>
          <article>
            <small>Unpaid-helper share</small>
            <strong>
              {state?.unpaid_helper_share != null
                ? `${(state.unpaid_helper_share * 100).toFixed(1)}%`
                : "—"}
            </strong>
            <p>Employed women classified as unpaid family helpers.</p>
          </article>
        </section>

        <section id="state-compare" className="compare-section">
          <div className="section-intro">
            <div>
              <div className="eyebrow">04 · State comparison</div>
              <h2>Compare the evidence</h2>
            </div>
            <p>Compare indicators across up to three states.</p>
          </div>
          <details className="compare-picker">
            <summary>Choose states · {comparison.length} selected</summary>
            <div className="compare-picker-content">
              <input
                className="control"
                aria-label="Search states"
                placeholder="Search states"
                value={compareQuery}
                onChange={(e) => setCompareQuery(e.target.value)}
              />
              <div>
                {compareOptions.map((s) => (
                  <label key={s.code}>
                    <input
                      type="checkbox"
                      checked={compare.includes(s.name)}
                      disabled={!compare.includes(s.name) && compare.length >= 3}
                      onChange={() => toggleCompare(s.name)}
                    />
                    {s.name}
                  </label>
                ))}
              </div>
              <small>Search to find a state. Select up to three.</small>
            </div>
          </details>
          {comparison.length ? (
            <div className="compare-state-grid">
              {comparison.map((s) => (
                <article className="compare-state-card" key={s.code}>
                  <h3>{s.name}</h3>
                  {compareRows.map((row) => (
                    <div className="context-row" key={row.label}>
                      <span>{row.label}</span>
                      <b>{row.value(s)}</b>
                    </div>
                  ))}
                </article>
              ))}
            </div>
          ) : (
            <div className="note-box">
              Choose a state to compare its indicators.
            </div>
          )}
        </section>
      </main>
    </>
  );
}
