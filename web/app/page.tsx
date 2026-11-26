"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import Nav from "@/components/Nav";
import HeatMap from "@/components/HeatMap";
import StateExplorer from "@/components/StateExplorer";
import DistrictMap from "@/components/DistrictMap";
import HeatWorkArtwork from "@/components/HeatWorkArtwork";
import StoryScrollytelling from "@/components/StoryScrollytelling";
import ClaimChip from "@/components/ClaimChip";
import {
  AnimatedMeter,
  Reveal,
  SegmentedPillToggle,
  StateSwap,
} from "@/components/MotionPrimitives";
import {
  loadSnapshot,
  loadDistrictSnapshot,
  type Snapshot,
  type DistrictMetric,
  type DistrictSnapshot,
  type CompositeSpec,
  describeState,
  formatNormalized,
  formatScore,
  getCompositeScore,
  getCompositeRank,
  meanHeatDays,
  meanWarmNights,
} from "@/lib/data";
import { notifyStateParamChange } from "@/lib/url";
import { InfoButton } from "@/components/ResearchSources";

type StateMetric = "composite" | "exposure" | "sensitivity" | "adaptive_capacity";

const SPEC_OPTIONS: { id: CompositeSpec; label: string; hint: string }[] = [
  {
    id: "spec_a",
    label: "Baseline index",
    hint: "Spec A: heat × outdoor work, unpaid helpers, and grid adequacy",
  },
  {
    id: "spec_b",
    label: "Climate-only exposure",
    hint: "Spec B: separates climate hazard from combined outdoor + unpaid work",
  },
  {
    id: "no_ac",
    label: "Without grid proxy",
    hint: "Omits the provisional CEA electricity shortfall proxy",
  },
];

export default function Overview() {
  const router = useRouter();
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [districtSnapshot, setDistrictSnapshot] = useState<DistrictSnapshot | null>(null);
  const [selected, setSelected] = useState("");
  const [mapLevel, setMapLevel] = useState<"state" | "district">("state");
  const [metric, setMetric] = useState<StateMetric>("composite");
  const [spec, setSpec] = useState<CompositeSpec>("spec_a");
  const [districtMetric, setDistrictMetric] = useState<DistrictMetric>("exposure");

  useEffect(() => {
    loadSnapshot()
      .then((data) => {
        setSnapshot(data);
        setSelected(
          new URLSearchParams(location.search).get("state") ?? data.states[0]?.name ?? "",
        );
      })
      .catch(console.error);
  }, []);

  useEffect(() => {
    if (mapLevel === "district" && !districtSnapshot) {
      loadDistrictSnapshot().then(setDistrictSnapshot).catch(console.error);
    }
  }, [mapLevel, districtSnapshot]);

  const states = useMemo(() => snapshot?.states ?? [], [snapshot]);
  const selectedState = states.find((s) => s.name === selected);

  const metricLabels: Record<StateMetric, string> = {
    composite: "Provisional heat-vulnerability index",
    exposure: "Heat & outdoor exposure",
    sensitivity: "Unpaid-work sensitivity",
    adaptive_capacity: "Grid adequacy proxy",
  };

  const districtMetricLabels: Record<DistrictMetric, string> = {
    exposure: "Exposure",
    sensitivity: "Sensitivity",
    lfpr: "Women’s LFPR",
    heat_days: "Heat-index days",
    warm_nights: "25°C nights",
  };

  const values = useMemo(
    () =>
      Object.fromEntries(
        states.map((s) => [
          s.name,
          metric === "composite" ? getCompositeScore(s, spec) : s[metric],
        ]),
      ),
    [states, metric, spec],
  );

  const districtValues = useMemo(
    () =>
      Object.fromEntries(
        Object.entries(districtSnapshot?.districts ?? {}).map(([key, row]) => [
          key,
          row[districtMetric],
        ]),
      ),
    [districtSnapshot, districtMetric],
  );

  const topStableStates = useMemo(
    () =>
      states
        .filter((s) => (s.rank ?? 99) <= 4)
        .sort((a, b) => (a.rank ?? 99) - (b.rank ?? 99)),
    [states],
  );

  const details = useMemo(
    () =>
      Object.fromEntries(
        states.map((s) => [
          s.name,
          {
            lfpr: s.lfpr,
            reliability: s.reliability,
            rank: getCompositeRank(s, spec) ?? undefined,
            rank_lo_90: spec === "spec_a" ? s.rank_lo_90 : undefined,
            rank_hi_90: spec === "spec_a" ? s.rank_hi_90 : undefined,
            composite: getCompositeScore(s, spec) ?? undefined,
          },
        ]),
      ),
    [states, spec],
  );

  const selectState = (name: string) => {
    setSelected(name);
    const url = new URL(location.href);
    if (name) url.searchParams.set("state", name);
    else url.searchParams.delete("state");
    history.replaceState({}, "", url);
    notifyStateParamChange();
  };

  const selectDistrictState = (name: string) => {
    const match = states.find(
      (state) =>
        state.name.toLowerCase().replace(/[^a-z0-9]/g, "") ===
        name.toLowerCase().replace(/[^a-z0-9]/g, ""),
    );
    if (match) selectState(match.name);
  };

  const formatDistrictValue = (value: number) =>
    districtMetric === "lfpr"
      ? `${(value * 100).toFixed(1)}%`
      : districtMetric === "heat_days" || districtMetric === "warm_nights"
        ? value.toFixed(0)
        : value.toFixed(2);

  const goProfile = (name: string) => {
    router.push(`/state?state=${encodeURIComponent(name)}`);
  };

  const jumpToAtlas = () => {
    document.getElementById("atlas")?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  const allValues = Object.values(values).filter(
    (v): v is number => v != null && Number.isFinite(v),
  );

  const selectedComposite = selectedState ? getCompositeScore(selectedState, spec) : null;
  const selectedRank = selectedState ? getCompositeRank(selectedState, spec) : null;
  const selectedHeatDays = selectedState ? meanHeatDays(selectedState) : null;
  const selectedWarmNights = selectedState ? meanWarmNights(selectedState) : null;

  const activeSpecLabel =
    SPEC_OPTIONS.find((opt) => opt.id === spec)?.label ?? "Baseline index";

  return (
    <>
      <Nav />
      <main className="container page overview-dashboard editorial-feature">
        {/* ACT I: EDITORIAL FEATURE MASTHEAD */}
        <header className="editorial-masthead">
          <div className="masthead-copy">
            <div className="masthead-eyebrow">
              <span>Data Story · Women, Heat &amp; Economy · India</span>
              <span className="provisional-badge">Provisional Index</span>
            </div>
            <h1 className="masthead-title">
              Where <em>Heat</em> Meets Women’s Work
            </h1>
            <p className="masthead-standfirst">
              Women’s workforce participation in India has climbed to 40.0%—concentrated
              in outdoor farming and unpaid family work just as daytime heat danger and
              warm nights intensify. We paired 11 years of satellite climate records with
              India’s 2025 labour survey to map where those pressures meet.
            </p>
            <div className="masthead-actions">
              <a className="cta-primary" href="#story">
                Read the findings ↓
              </a>
              <button type="button" className="cta-secondary" onClick={jumpToAtlas}>
                Explore the India atlas →
              </button>
            </div>
            <div className="masthead-meta-strip">
              <span>33 states · 326 districts</span>
              <span>NASA POWER 2015–2025</span>
              <span>PLFS 2025 · TUS 2024</span>
              <span>Descriptive · not causal</span>
            </div>
          </div>
          <div className="masthead-art">
            <HeatWorkArtwork />
            <span className="masthead-art-caption">
              Editorial illustration · women’s outdoor and rural labour under rising heat
            </span>
          </div>
        </header>

        {/* ACT II: WRAPPED-STYLE BOLD HEADLINE CARDS */}
        <Reveal>
          <section className="wrapped-grid" aria-label="Headline research findings">
            <article className="wrapped-card tone-terracotta">
              <span className="wrapped-kicker">Top-quartile stability</span>
              <strong className="wrapped-figure">
                {topStableStates.length ? `${topStableStates.length} States` : "4 States"}
              </strong>
              <p>
                <strong>
                  {topStableStates.length
                    ? topStableStates.map((s) => s.name).join(", ")
                    : "Jharkhand, Rajasthan, Bihar, Uttar Pradesh"}
                </strong>{" "}
                stay in the highest quartile across 94–100% of weight combinations.
              </p>
              <div className="wrapped-foot">
                <span className="provisional-badge">Provisional · 1,000 draws</span>
              </div>
            </article>

            <article className="wrapped-card tone-plum">
              <span className="wrapped-kicker">India’s female workforce</span>
              <strong className="wrapped-figure">40.0%</strong>
              <p>
                Women aged 15+ in the labour force (usual status, 2025)—up from 30.0% in
                2019–20, with rural participation at 45.9%.
              </p>
              <div className="wrapped-foot">
                <ClaimChip claimId="C001" claims={snapshot?.claims} />
                <ClaimChip claimId="C008" claims={snapshot?.claims} />
              </div>
            </article>

            <article className="wrapped-card tone-saffron">
              <span className="wrapped-kicker">The second shift at home</span>
              <strong className="wrapped-figure">
                289 <small>vs</small> 88 min
              </strong>
              <p>
                Daily unpaid domestic work for women vs. men (age 6+, TUS 2024)—a{" "}
                <strong>3.3× gap</strong> with 81.5% female vs. 27.1% male participation.
              </p>
              <div className="wrapped-foot">
                <ClaimChip claimId="C007" claims={snapshot?.claims} />
                <ClaimChip claimId="C011" claims={snapshot?.claims} />
              </div>
            </article>

            <article className="wrapped-card tone-teal">
              <span className="wrapped-kicker">Summer grid strain</span>
              <strong className="wrapped-figure">270.82 GW</strong>
              <p>
                All-India peak power demand recorded on 21 May 2026—while state grid
                adequacy varies sharply and does not capture household cooling access.
              </p>
              <div className="wrapped-foot">
                <ClaimChip claimId="C017" claims={snapshot?.claims} />
              </div>
            </article>
          </section>
        </Reveal>

        {/* ACT III: INTERACTIVE SCROLLYTELLING */}
        <StoryScrollytelling
          states={states}
          claims={snapshot?.claims}
          onSelectState={selectState}
          onJumpToAtlas={jumpToAtlas}
        />

        {/* ACT IV: FULL INTERACTIVE ATLAS & EXPLORER */}
        <section id="atlas" className="atlas-chapter">
          <div className="atlas-chapter-head">
            <div>
              <div className="editorial-kicker">Part II · Interactive Atlas</div>
              <h2 className="editorial-display">
                Explore every state and district
              </h2>
              <p className="editorial-lead">
                Switch between all 33 states and 326 matched districts, test sensitivity
                specifications, or open any state’s full climate and work profile.
              </p>
            </div>
            <label className="atlas-jump-picker">
              <span>Jump directly to a state</span>
              <select
                className="control"
                value={selected}
                onChange={(e) => selectState(e.target.value)}
              >
                <option value="">All India</option>
                {states.map((s) => (
                  <option key={s.code}>{s.name}</option>
                ))}
              </select>
            </label>
          </div>

          <section className="overview-main-grid story-map-grid">
            <article className="panel overview-map-panel">
              <div className="overview-map-heading">
                <div>
                  <div className="eyebrow map-eyebrow">
                    Interactive Choropleth
                    {mapLevel === "state" && metric === "composite" && (
                      <span className="provisional-badge">Provisional</span>
                    )}
                  </div>
                  <h3 className="compact-section-title">
                    {mapLevel === "state"
                      ? `${metricLabels[metric]} by state`
                      : `${districtMetricLabels[districtMetric]} by district`}{" "}
                    <InfoButton
                      sourceId="district-boundaries"
                      label="Read map source and coverage details"
                    />
                  </h3>
                  <p>
                    {mapLevel === "state"
                      ? "Click any state to read its heat load and women’s work profile."
                      : "326 design-valid districts with matched estimates; grey districts lack a matched estimate."}
                  </p>
                </div>
                <div className="map-controls">
                  <label>
                    Map level
                    <select
                      className="control"
                      value={mapLevel}
                      onChange={(e) => {
                        const nextLevel = e.target.value as "state" | "district";
                        setMapLevel(nextLevel);
                        if (nextLevel === "state") setMetric("composite");
                      }}
                    >
                      <option value="state">States (33)</option>
                      <option value="district">Districts (326)</option>
                    </select>
                  </label>
                  <label>
                    Map metric
                    {mapLevel === "state" ? (
                      <select
                        className="control"
                        value={metric}
                        onChange={(e) => setMetric(e.target.value as StateMetric)}
                      >
                        {Object.entries(metricLabels).map(([key, label]) => (
                          <option value={key} key={key}>
                            {label}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <select
                        className="control"
                        value={districtMetric}
                        onChange={(e) =>
                          setDistrictMetric(e.target.value as DistrictMetric)
                        }
                      >
                        {Object.entries(districtMetricLabels).map(([key, label]) => (
                          <option value={key} key={key}>
                            {label}
                          </option>
                        ))}
                      </select>
                    )}
                  </label>
                </div>
              </div>

              {mapLevel === "state" && metric === "composite" && (
                <div className="map-spec-row">
                  <SegmentedPillToggle
                    options={SPEC_OPTIONS}
                    value={spec}
                    onChange={setSpec}
                    layoutId="map-spec-pill"
                    ariaLabel="Index sensitivity view"
                  />
                </div>
              )}

              <div className="map-selected-label">{selected || "All India"}</div>
              {mapLevel === "state" ? (
                <HeatMap
                  values={values}
                  details={details}
                  selectedState={selected}
                  onSelect={selectState}
                  metricLabel={
                    metric === "composite"
                      ? `${metricLabels[metric]} (${activeSpecLabel})`
                      : metricLabels[metric]
                  }
                />
              ) : (
                <DistrictMap
                  values={districtValues}
                  metricLabel={districtMetricLabels[districtMetric]}
                  formatValue={formatDistrictValue}
                  onSelectState={selectDistrictState}
                />
              )}
            </article>

            <aside className="overview-side story-work-panel">
              <article className="panel labour-panel">
                <div className="labour-heading">
                  <div>
                    <div className="eyebrow work-eyebrow">State Dossier</div>
                    <h2>{selectedState ? selectedState.name : "Choose a state"}</h2>
                  </div>
                  <InfoButton
                    sourceId="labour-indicators"
                    label="Read labour indicator definitions and sources"
                  />
                </div>

                {selectedState ? (
                  <StateSwap stateKey={`${selectedState.code}-${spec}`}>
                    <p className="state-story-lead">
                      {describeState(selectedState, states.length)}
                    </p>

                    {selectedComposite != null && (
                      <div className="overview-composite-box">
                        <div className="overview-composite-head">
                          <span>{activeSpecLabel}</span>
                          <span className="provisional-badge">Provisional</span>
                        </div>
                        <div className="overview-composite-main">
                          <strong
                            title={`Exact value: ${formatNormalized(selectedComposite)}`}
                          >
                            {formatScore(selectedComposite)}
                          </strong>
                          <span>
                            {selectedRank != null
                              ? `#${selectedRank} of ${states.length}`
                              : activeSpecLabel}
                          </span>
                        </div>
                        <div className="overview-composite-meta">
                          {selectedState.rank_lo_90 != null &&
                            selectedState.rank_hi_90 != null && (
                              <span>
                                Likely rank range (90%):{" "}
                                <b>
                                  {selectedState.rank_lo_90}–{selectedState.rank_hi_90}
                                </b>
                              </span>
                            )}
                          {selectedState.quartile_stability != null && (
                            <span>
                              Quartile stability:{" "}
                              <b>{(selectedState.quartile_stability * 100).toFixed(0)}%</b>
                            </span>
                          )}
                        </div>
                        <div className="overview-composite-specs">
                          <span>
                            Climate-only:{" "}
                            <b>
                              {selectedState.spec_b_rank != null
                                ? `#${selectedState.spec_b_rank}`
                                : "—"}
                            </b>
                          </span>
                          <span>
                            Without grid proxy:{" "}
                            <b>
                              {selectedState.no_ac_rank != null
                                ? `#${selectedState.no_ac_rank}`
                                : "—"}
                            </b>
                          </span>
                        </div>
                      </div>
                    )}

                    <div className="overview-heat-mini">
                      <div>
                        <small>Danger-heat days</small>
                        <strong>
                          {selectedHeatDays != null
                            ? `${Math.round(selectedHeatDays)}/yr`
                            : "—"}
                        </strong>
                        <span>HI ≥ 41°C · 11-yr avg</span>
                      </div>
                      <div>
                        <small>Warm nights</small>
                        <strong>
                          {selectedWarmNights != null
                            ? `${Math.round(selectedWarmNights)}/yr`
                            : "—"}
                        </strong>
                        <span>Tmin ≥ 25°C · 11-yr avg</span>
                      </div>
                    </div>

                    <div className="work-lfpr">
                      <span>Women’s labour force participation</span>
                      <strong>
                        {selectedState.lfpr == null
                          ? "—"
                          : `${(selectedState.lfpr * 100).toFixed(1)}%`}
                      </strong>
                    </div>
                    <div className="work-share-list">
                      <div className="work-share-item">
                        <div>
                          <span>Outdoor-work share</span>
                          <b>
                            {selectedState.outdoor_share == null
                              ? "—"
                              : `${(selectedState.outdoor_share * 100).toFixed(1)}%`}
                          </b>
                        </div>
                        <i aria-hidden="true">
                          <AnimatedMeter ratio={selectedState.outdoor_share ?? 0} />
                        </i>
                      </div>
                      <div className="work-share-item unpaid">
                        <div>
                          <span>Unpaid-helper share</span>
                          <b>
                            {selectedState.unpaid_helper_share == null
                              ? "—"
                              : `${(selectedState.unpaid_helper_share * 100).toFixed(1)}%`}
                          </b>
                        </div>
                        <i aria-hidden="true">
                          <AnimatedMeter ratio={selectedState.unpaid_helper_share ?? 0} />
                        </i>
                      </div>
                    </div>
                    <div className="work-status">
                      <span>Survey precision</span>
                      <b>{selectedState.reliability ?? "—"}</b>
                    </div>
                    <button
                      type="button"
                      className="panel-profile-cta"
                      onClick={() => goProfile(selectedState.name)}
                    >
                      Open {selectedState.name} full profile →
                    </button>
                  </StateSwap>
                ) : (
                  <div className="note-box">
                    Choose a state on the map to read its heat load and women’s work profile.
                  </div>
                )}
              </article>
            </aside>
          </section>

          <StateExplorer
            states={states}
            selected={selected}
            onSelect={selectState}
            onOpenProfile={goProfile}
            specs={snapshot?.meta.specs}
            spec={spec}
            onSpecChange={setSpec}
          />
        </section>

        {/* ACT V: PROGRESSIVE DISCLOSURE METHODOLOGY & FOOTER */}
        <details className="editorial-method-drawer">
          <summary>
            How this index is constructed &amp; key caveats (read before citing)
          </summary>
          <div className="editorial-method-grid">
            <div>
              <h4>Provisional formula</h4>
              <p>
                Geometric mean of Heat × Outdoor-Work Exposure, Unpaid-Helper
                Sensitivity, and Inverse Grid Adequacy across 33 joined states/UTs
                (Jammu &amp; Kashmir, Ladakh, and Andaman &amp; Nicobar Islands lack
                matched CEA state series and are excluded, not imputed).
              </p>
            </div>
            <div>
              <h4>Descriptive, not causal</h4>
              <p>
                This atlas documents where extreme heat and women’s vulnerable work
                co-occur. Input years differ (climate 2015–2025, PLFS 2025, CEA
                2020–2023), and results do not establish causal impacts on health,
                hours worked, or earnings.
              </p>
            </div>
            <div>
              <h4>Known proxy limits</h4>
              <p>
                Heat-index days pair daily Tmax with daily-mean humidity (upper-bound
                proxy); warm nights use a fixed 25°C sensitivity threshold; CEA state
                shortfall measures grid adequacy, not household cooling ownership.
              </p>
            </div>
          </div>
        </details>

        <section className="overview-footnote">
          <span>
            Snapshot · {snapshot?.meta.generated_on ?? "—"} · Climate 2015–2025 · PLFS
            2025 · TUS 2024{" "}
            <InfoButton
              sourceId="methodology"
              label="Read data periods and calculation details"
            />
          </span>
          <Link href={selected ? `/state?state=${encodeURIComponent(selected)}` : "/state"}>
            Open state profile ↗
          </Link>
        </section>

        {selectedState && (
          <div className="overview-selected-detail" aria-live="polite">
            <strong>{selectedState.name}</strong>
            <span>
              {selectedComposite != null
                ? `Composite ${formatScore(selectedComposite)} · `
                : ""}
              Exposure {formatScore(selectedState.exposure)} · Sensitivity{" "}
              {formatScore(selectedState.sensitivity)} · Grid adequacy{" "}
              {formatScore(selectedState.adaptive_capacity)}
            </span>
          </div>
        )}
        <div className="overview-scale-extent" aria-hidden="true">
          {allValues.length
            ? `${formatScore(Math.min(...allValues))}–${formatScore(Math.max(...allValues))}`
            : ""}
        </div>
      </main>
    </>
  );
}
