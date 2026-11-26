"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import {
  formatScore,
  meanHeatDays,
  meanWarmNights,
  type ClaimRecord,
  type StateRecord,
} from "@/lib/data";
import ClaimChip from "@/components/ClaimChip";

interface StoryScrollytellingProps {
  states: StateRecord[];
  claims?: ClaimRecord[];
  onSelectState: (name: string) => void;
  onJumpToAtlas: () => void;
}

const CHAPTERS = [
  {
    id: "heat",
    num: "01",
    kicker: "The climate backdrop",
    title: "Heat now lingers well past sunset",
    body: "Across northern plains and coastal states, high daytime heat-index days coincide with over 100 warm nights (≥ 25°C) a year—narrowing the overnight recovery window between work shifts.",
    highlight: "Bihar averages 179 danger-heat days and 144 warm nights/yr; Rajasthan averages 161 days and 111 nights.",
    states: ["Bihar", "Rajasthan", "Uttar Pradesh", "Tamil Nadu"],
  },
  {
    id: "labour",
    num: "02",
    kicker: "Where women work",
    title: "Outdoor labour and unpaid family work move together",
    body: "States with the highest shares of employed women in agriculture, construction, and casual labour are largely the same states with the highest shares of unpaid family helpers (r = 0.70)—concentrating exposure where formal wages and workplace protections are thinnest.",
    highlight: "In Jharkhand and Rajasthan, over 80% of employed women work in outdoor sectors and 42–51% work as unpaid helpers.",
    states: ["Jharkhand", "Rajasthan", "Bihar", "Madhya Pradesh"],
  },
  {
    id: "collision",
    num: "03",
    kicker: "The provisional index",
    title: "Four states stay at the top under nearly every weighting test",
    body: "Even when component weights are shuffled across 1,000 Dirichlet draws, Jharkhand, Rajasthan, Bihar, and Uttar Pradesh remain in the highest quartile 94–100% of the time.",
    highlight: "Horizontal bars show each state’s 90% rank interval—making ranking uncertainty visible instead of hiding it.",
    states: ["Jharkhand", "Rajasthan", "Bihar", "Uttar Pradesh"],
  },
  {
    id: "cushion",
    num: "04",
    kicker: "The missing cushion",
    title: "Unpaid care at home and uneven power systems compound the strain",
    body: "Beyond paid or farm work, women aged 6+ spend 289 minutes/day on unpaid domestic services versus 88 minutes for men. Meanwhile, state grid-adequacy proxies vary widely and cannot measure whether a household can afford or run cooling.",
    highlight: "All findings summarize descriptive co-occurrence across states—they highlight where gender-responsive heat plans matter most, not causal effects.",
    states: ["Jharkhand", "Nagaland", "Bihar", "Rajasthan"],
  },
] as const;

type ChapterId = (typeof CHAPTERS)[number]["id"];

export default function StoryScrollytelling({
  states,
  claims,
  onSelectState,
  onJumpToAtlas,
}: StoryScrollytellingProps) {
  const [activeId, setActiveId] = useState<ChapterId>("heat");
  const stepRefs = useRef<Record<string, HTMLElement | null>>({});
  const reduced = useReducedMotion();

  useEffect(() => {
    if (typeof IntersectionObserver === "undefined") return;
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((e) => e.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio);
        const top = visible[0]?.target.getAttribute("data-chapter") as ChapterId | null;
        if (top) setActiveId(top);
      },
      { rootMargin: "-28% 0px -42% 0px", threshold: [0.15, 0.45, 0.75] },
    );

    CHAPTERS.forEach((ch) => {
      const el = stepRefs.current[ch.id];
      if (el) observer.observe(el);
    });
    return () => observer.disconnect();
  }, []);

  const enriched = useMemo(
    () =>
      states.map((s) => ({
        state: s,
        heatDays: meanHeatDays(s) ?? 0,
        warmNights: meanWarmNights(s) ?? 0,
        outdoorPct: (s.outdoor_share ?? 0) * 100,
        unpaidPct: (s.unpaid_helper_share ?? 0) * 100,
      })),
    [states],
  );

  const top8 = useMemo(
    () =>
      [...states]
        .filter((s) => s.rank != null && s.composite != null)
        .sort((a, b) => (a.rank ?? 99) - (b.rank ?? 99))
        .slice(0, 8),
    [states],
  );

  const activeChapter = CHAPTERS.find((c) => c.id === activeId) ?? CHAPTERS[0];

  const handleInspect = (name: string) => {
    onSelectState(name);
    onJumpToAtlas();
  };

  return (
    <section
      id="story"
      className="scrolly-section"
      aria-labelledby="scrolly-heading"
    >
      <div className="scrolly-intro">
        <div className="editorial-kicker">Part I · What the data shows</div>
        <h2 id="scrolly-heading" className="editorial-display">
          Four findings from a decade of heat and women’s work
        </h2>
        <p className="editorial-lead">
          Scroll through each chapter—or click a step—to watch the live state data
          re-frame the story. Every point below is computed directly from NASA POWER
          (2015–2025), PLFS 2025, TUS 2024, and CEA records.
        </p>
        <div className="scrolly-pills" role="tablist" aria-label="Story chapters">
          {CHAPTERS.map((ch) => (
            <button
              key={ch.id}
              type="button"
              role="tab"
              aria-selected={activeId === ch.id}
              className={activeId === ch.id ? "is-active" : ""}
              onClick={() => {
                setActiveId(ch.id);
                stepRefs.current[ch.id]?.scrollIntoView({
                  behavior: reduced ? "auto" : "smooth",
                  block: "center",
                });
              }}
            >
              <span>{ch.num}</span> {ch.kicker}
            </button>
          ))}
        </div>
      </div>

      <div className="scrolly-layout">
        <div className="scrolly-steps">
          {CHAPTERS.map((ch) => {
            const isActive = activeId === ch.id;
            return (
              <article
                key={ch.id}
                data-chapter={ch.id}
                ref={(el) => {
                  stepRefs.current[ch.id] = el;
                }}
                className={`scrolly-step ${isActive ? "is-active" : ""}`}
                onClick={() => setActiveId(ch.id)}
              >
                <div className="scrolly-step-meta">
                  <span className="scrolly-step-num">{ch.num}</span>
                  <span className="scrolly-step-kicker">{ch.kicker}</span>
                </div>
                <h3>{ch.title}</h3>
                <p>{ch.body}</p>
                <blockquote className="scrolly-callout">{ch.highlight}</blockquote>
                {ch.id === "cushion" && (
                  <div className="scrolly-claims-row">
                    <ClaimChip claimId="C007" claims={claims} />
                    <ClaimChip claimId="C011" claims={claims} />
                    <ClaimChip claimId="C017" claims={claims} />
                  </div>
                )}
                <div className="scrolly-state-tags">
                  {ch.states.map((stName) => (
                    <button
                      key={stName}
                      type="button"
                      className="scrolly-state-pill"
                      onClick={(e) => {
                        e.stopPropagation();
                        handleInspect(stName);
                      }}
                    >
                      Inspect {stName} ↗
                    </button>
                  ))}
                </div>
              </article>
            );
          })}
        </div>

        <aside className="scrolly-stage" aria-live="polite">
          <div className="scrolly-stage-card">
            <div className="scrolly-stage-head">
              <div>
                <span className="scrolly-stage-badge">
                  Chapter {activeChapter.num} of 04
                </span>
                <h3>
                  {activeId === "heat" && "Daytime danger heat vs. warm nights (33 states)"}
                  {activeId === "labour" && "Outdoor work vs. unpaid family helpers (r = 0.70)"}
                  {activeId === "collision" && "Top 8 states & 90% weight-uncertainty intervals"}
                  {activeId === "cushion" && "Unpaid home care & state grid adequacy"}
                </h3>
              </div>
              <button
                type="button"
                className="scrolly-atlas-link"
                onClick={onJumpToAtlas}
              >
                Full map ↓
              </button>
            </div>

            <AnimatePresence mode="wait" initial={false}>
              <motion.div
                key={activeId}
                initial={reduced ? { opacity: 1 } : { opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={reduced ? { opacity: 1 } : { opacity: 0, y: -6 }}
                transition={{ duration: reduced ? 0 : 0.22, ease: [0.22, 1, 0.36, 1] }}
                className="scrolly-stage-body"
              >
                {activeId === "heat" && (
                  <HeatScatterPlot
                    data={enriched}
                    onSelect={handleInspect}
                  />
                )}
                {activeId === "labour" && (
                  <LabourScatterPlot
                    data={enriched}
                    onSelect={handleInspect}
                  />
                )}
                {activeId === "collision" && (
                  <TopRanksIntervalChart
                    top8={top8}
                    onSelect={handleInspect}
                  />
                )}
                {activeId === "cushion" && (
                  <CushionContrastView
                    states={states}
                    onSelect={handleInspect}
                  />
                )}
              </motion.div>
            </AnimatePresence>

            <div className="scrolly-stage-foot">
              <span>
                {activeId === "heat" &&
                  "NASA POWER population-weighted annual means (2015–2025). Click any highlighted state dot to inspect it on the map."}
                {activeId === "labour" &&
                  "PLFS 2025 state estimates for employed women aged 15+ (usual status). Dashed line illustrates positive co-movement (r = 0.70)."}
                {activeId === "collision" &&
                  "Provisional Spec A composite (0–1) with 5th–95th percentile rank bounds across 1,000 Dirichlet weight draws."}
                {activeId === "cushion" &&
                  "TUS 2024 national averages (age 6+, per participant) alongside CEA state electricity adequacy proxy (2020–2023)."}
              </span>
            </div>
          </div>
        </aside>
      </div>
    </section>
  );
}

function HeatScatterPlot({
  data,
  onSelect,
}: {
  data: { state: StateRecord; heatDays: number; warmNights: number }[];
  onSelect: (name: string) => void;
}) {
  const [hovered, setHovered] = useState<{
    state: StateRecord;
    heatDays: number;
    warmNights: number;
    xPct: number;
    yPct: number;
  } | null>(null);

  const w = 580;
  const h = 340;
  const left = 56;
  const right = 26;
  const top = 22;
  const bottom = 46;
  const maxX = Math.max(220, ...data.map((d) => d.heatDays));
  const maxY = Math.max(220, ...data.map((d) => d.warmNights));
  const x = (v: number) => left + (v / maxX) * (w - left - right);
  const y = (v: number) => h - bottom - (v / maxY) * (h - top - bottom);
  const spotlights = new Set(["Bihar", "Rajasthan", "Uttar Pradesh", "Tamil Nadu", "Jharkhand"]);

  return (
    <div className="scrolly-svg-wrap" onMouseLeave={() => setHovered(null)}>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-label="Scatter plot of mean annual danger-heat days versus mean warm nights across 33 Indian states"
        className="scrolly-svg"
      >
        <rect
          x={x(100)}
          y={top}
          width={w - right - x(100)}
          height={y(100) - top}
          fill="var(--story-terracotta)"
          fillOpacity={0.07}
        />
        <text
          x={w - right - 8}
          y={top + 16}
          textAnchor="end"
          fontSize="10"
          fontWeight="700"
          fill="var(--story-terracotta)"
        >
          HIGH DAY + NIGHT HEAT
        </text>

        {[0, 50, 100, 150, 200].map((tick) => (
          <g key={`y-${tick}`}>
            <line x1={left} x2={w - right} y1={y(tick)} y2={y(tick)} stroke="var(--line)" />
            <text x={left - 8} y={y(tick) + 4} textAnchor="end" fontSize="10" fill="var(--muted)">
              {tick}
            </text>
          </g>
        ))}
        {[0, 50, 100, 150, 200].map((tick) => (
          <g key={`x-${tick}`}>
            <line x1={x(tick)} x2={x(tick)} y1={h - bottom} y2={h - bottom + 5} stroke="var(--line)" />
            <text x={x(tick)} y={h - bottom + 18} textAnchor="middle" fontSize="10" fill="var(--muted)">
              {tick}
            </text>
          </g>
        ))}

        {data.map(({ state, heatDays, warmNights }) => {
          const isSpot = spotlights.has(state.name);
          const isHovered = hovered?.state.code === state.code;
          const dimmed = hovered != null && !isHovered;
          const cx = x(heatDays);
          const cy = y(warmNights);
          return (
            <g
              key={state.code}
              style={{ cursor: "pointer" }}
              tabIndex={0}
              role="button"
              aria-label={`${state.name}: ${Math.round(heatDays)} danger-heat days and ${Math.round(warmNights)} warm nights per year`}
              onMouseEnter={() =>
                setHovered({ state, heatDays, warmNights, xPct: (cx / w) * 100, yPct: (cy / h) * 100 })
              }
              onFocus={() =>
                setHovered({ state, heatDays, warmNights, xPct: (cx / w) * 100, yPct: (cy / h) * 100 })
              }
              onBlur={() => setHovered(null)}
              onClick={() => onSelect(state.name)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  onSelect(state.name);
                }
              }}
            >
              <circle
                cx={cx}
                cy={cy}
                r={isHovered ? 9.5 : isSpot ? 7 : 4.8}
                fill={isHovered || isSpot ? "var(--story-terracotta)" : "var(--accent-a)"}
                fillOpacity={dimmed ? 0.2 : isHovered ? 1 : isSpot ? 0.92 : 0.55}
                stroke="var(--card)"
                strokeWidth={isHovered ? 2.5 : isSpot ? 2 : 1}
              />
              {isSpot && !dimmed && (
                <text
                  x={cx + (state.name === "Tamil Nadu" ? -10 : 10)}
                  y={cy + (state.name === "Jharkhand" ? 14 : -4)}
                  textAnchor={state.name === "Tamil Nadu" ? "end" : "start"}
                  fontSize="11"
                  fontWeight="700"
                  fill="var(--ink)"
                >
                  {state.name}
                </text>
              )}
            </g>
          );
        })}

        <text x={(left + w - right) / 2} y={h - 8} textAnchor="middle" fontSize="11" fill="var(--muted)">
          Mean danger-heat days per year (HI ≥ 41°C)
        </text>
        <text
          x={16}
          y={(top + h - bottom) / 2}
          textAnchor="middle"
          fontSize="11"
          fill="var(--muted)"
          transform={`rotate(-90 16 ${(top + h - bottom) / 2})`}
        >
          Mean warm nights per year (Tmin ≥ 25°C)
        </text>
      </svg>

      {hovered && (
        <div
          className="scrolly-tooltip"
          style={{
            left: `${Math.min(72, Math.max(12, hovered.xPct))}%`,
            top: `${Math.max(10, hovered.yPct - 18)}%`,
          }}
        >
          <strong>
            {hovered.state.name}
            {hovered.state.rank != null ? ` · #${hovered.state.rank}` : ""}
          </strong>
          <span>{Math.round(hovered.heatDays)} danger-heat days/yr</span>
          <span>{Math.round(hovered.warmNights)} warm nights/yr</span>
          <small>Click to inspect on atlas</small>
        </div>
      )}
    </div>
  );
}

function LabourScatterPlot({
  data,
  onSelect,
}: {
  data: { state: StateRecord; outdoorPct: number; unpaidPct: number }[];
  onSelect: (name: string) => void;
}) {
  const [hovered, setHovered] = useState<{
    state: StateRecord;
    outdoorPct: number;
    unpaidPct: number;
    xPct: number;
    yPct: number;
  } | null>(null);

  const w = 580;
  const h = 340;
  const left = 56;
  const right = 26;
  const top = 22;
  const bottom = 46;
  const x = (v: number) => left + (v / 100) * (w - left - right);
  const y = (v: number) => h - bottom - (v / 60) * (h - top - bottom);
  const spotlights = new Set(["Jharkhand", "Rajasthan", "Bihar", "Uttar Pradesh", "Kerala", "Delhi"]);

  const n = Math.max(data.length, 1);
  const mx = data.reduce((a, d) => a + d.outdoorPct, 0) / n;
  const my = data.reduce((a, d) => a + d.unpaidPct, 0) / n;
  const num = data.reduce((a, d) => a + (d.outdoorPct - mx) * (d.unpaidPct - my), 0);
  const den = data.reduce((a, d) => a + (d.outdoorPct - mx) ** 2, 0) || 1;
  const slope = num / den;
  const y0 = Math.max(0, Math.min(60, my + slope * (5 - mx)));
  const y1 = Math.max(0, Math.min(60, my + slope * (92 - mx)));

  return (
    <div className="scrolly-svg-wrap" onMouseLeave={() => setHovered(null)}>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-label="Scatter plot of women's outdoor-work share versus unpaid family helper share across 33 Indian states, correlation r equals 0.70"
        className="scrolly-svg"
      >
        {[0, 15, 30, 45, 60].map((tick) => (
          <g key={`y-${tick}`}>
            <line x1={left} x2={w - right} y1={y(tick)} y2={y(tick)} stroke="var(--line)" />
            <text x={left - 8} y={y(tick) + 4} textAnchor="end" fontSize="10" fill="var(--muted)">
              {tick}%
            </text>
          </g>
        ))}
        {[0, 25, 50, 75, 100].map((tick) => (
          <g key={`x-${tick}`}>
            <line x1={x(tick)} x2={x(tick)} y1={h - bottom} y2={h - bottom + 5} stroke="var(--line)" />
            <text x={x(tick)} y={h - bottom + 18} textAnchor="middle" fontSize="10" fill="var(--muted)">
              {tick}%
            </text>
          </g>
        ))}

        <line
          x1={x(5)}
          y1={y(y0)}
          x2={x(92)}
          y2={y(y1)}
          stroke="var(--story-plum)"
          strokeWidth="2"
          strokeDasharray="6 4"
          strokeOpacity="0.65"
        />
        <text
          x={x(90)}
          y={y(y1) - 8}
          textAnchor="end"
          fontSize="10"
          fontWeight="700"
          fill="var(--story-plum)"
        >
          r = 0.70
        </text>

        {data.map(({ state, outdoorPct, unpaidPct }) => {
          const isSpot = spotlights.has(state.name);
          const isHovered = hovered?.state.code === state.code;
          const dimmed = hovered != null && !isHovered;
          const high = outdoorPct >= 65 && unpaidPct >= 28;
          const cx = x(outdoorPct);
          const cy = y(unpaidPct);
          return (
            <g
              key={state.code}
              style={{ cursor: "pointer" }}
              tabIndex={0}
              role="button"
              aria-label={`${state.name}: ${outdoorPct.toFixed(1)} percent outdoor work, ${unpaidPct.toFixed(1)} percent unpaid helper`}
              onMouseEnter={() =>
                setHovered({ state, outdoorPct, unpaidPct, xPct: (cx / w) * 100, yPct: (cy / h) * 100 })
              }
              onFocus={() =>
                setHovered({ state, outdoorPct, unpaidPct, xPct: (cx / w) * 100, yPct: (cy / h) * 100 })
              }
              onBlur={() => setHovered(null)}
              onClick={() => onSelect(state.name)}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  onSelect(state.name);
                }
              }}
            >
              <circle
                cx={cx}
                cy={cy}
                r={isHovered ? 9.5 : isSpot ? 7 : 4.8}
                fill={high ? "var(--story-terracotta)" : "var(--story-plum)"}
                fillOpacity={dimmed ? 0.2 : isHovered ? 1 : isSpot ? 0.92 : 0.55}
                stroke="var(--card)"
                strokeWidth={isHovered ? 2.5 : isSpot ? 2 : 1}
              />
              {isSpot && !dimmed && (
                <text
                  x={cx + (outdoorPct > 78 ? -10 : 10)}
                  y={cy + (state.name === "Uttar Pradesh" ? 14 : -5)}
                  textAnchor={outdoorPct > 78 ? "end" : "start"}
                  fontSize="11"
                  fontWeight="700"
                  fill="var(--ink)"
                >
                  {state.name}
                </text>
              )}
            </g>
          );
        })}

        <text x={(left + w - right) / 2} y={h - 8} textAnchor="middle" fontSize="11" fill="var(--muted)">
          Employed women in outdoor sectors (%)
        </text>
        <text
          x={16}
          y={(top + h - bottom) / 2}
          textAnchor="middle"
          fontSize="11"
          fill="var(--muted)"
          transform={`rotate(-90 16 ${(top + h - bottom) / 2})`}
        >
          Unpaid family helpers (% of employed women)
        </text>
      </svg>

      {hovered && (
        <div
          className="scrolly-tooltip"
          style={{
            left: `${Math.min(72, Math.max(12, hovered.xPct))}%`,
            top: `${Math.max(10, hovered.yPct - 18)}%`,
          }}
        >
          <strong>
            {hovered.state.name}
            {hovered.state.rank != null ? ` · #${hovered.state.rank}` : ""}
          </strong>
          <span>{hovered.outdoorPct.toFixed(1)}% outdoor work</span>
          <span>{hovered.unpaidPct.toFixed(1)}% unpaid helpers</span>
          <small>Click to inspect on atlas</small>
        </div>
      )}
    </div>
  );
}

function TopRanksIntervalChart({
  top8,
  onSelect,
}: {
  top8: StateRecord[];
  onSelect: (name: string) => void;
}) {
  return (
    <div className="scrolly-rank-list" role="list" aria-label="Top 8 states by provisional composite with 90 percent rank intervals">
      {top8.map((s) => {
        const lo = s.rank_lo_90 ?? s.rank ?? 1;
        const hi = s.rank_hi_90 ?? s.rank ?? 1;
        const med = s.rank_median ?? s.rank ?? 1;
        const leftPct = ((lo - 1) / 32) * 100;
        const widthPct = Math.max(3, ((hi - lo) / 32) * 100);
        const dotPct = ((med - 1) / 32) * 100;
        const topFour = (s.rank ?? 99) <= 4;
        return (
          <button
            key={s.code}
            type="button"
            role="listitem"
            className={`scrolly-rank-row ${topFour ? "is-top-four" : ""}`}
            onClick={() => onSelect(s.name)}
          >
            <span className="scrolly-rank-num">#{s.rank}</span>
            <span className="scrolly-rank-name">
              <b>{s.name}</b>
              <small>
                Score {s.composite != null ? formatScore(s.composite) : "—"} ·{" "}
                {s.quartile_stability != null
                  ? `${Math.round(s.quartile_stability * 100)}% stable`
                  : ""}
              </small>
            </span>
            <span className="scrolly-rank-track" aria-hidden="true">
              <span
                className="scrolly-rank-band"
                style={{ left: `${leftPct}%`, width: `${widthPct}%` }}
              />
              <span className="scrolly-rank-dot" style={{ left: `${dotPct}%` }} />
            </span>
            <span className="scrolly-rank-range">#{lo}–{hi}</span>
          </button>
        );
      })}
      <div className="scrolly-rank-axis">
        <span>Rank #1 (Highest)</span>
        <span>90% Dirichlet rank range</span>
        <span>Rank #33</span>
      </div>
    </div>
  );
}

function CushionContrastView({
  states,
  onSelect,
}: {
  states: StateRecord[];
  onSelect: (name: string) => void;
}) {
  const lowestGrid = useMemo(
    () => [...states].sort((a, b) => a.adaptive_capacity - b.adaptive_capacity).slice(0, 4),
    [states],
  );

  return (
    <div className="scrolly-cushion">
      <div className="cushion-tus-block">
        <div className="cushion-kicker">Time Use Survey 2024 · National unpaid domestic work</div>
        <div className="cushion-bar-row">
          <span>Women (age 6+)</span>
          <div className="cushion-bar-track">
            <div className="cushion-bar-fill women" style={{ width: "100%" }} />
          </div>
          <strong>289 min/day</strong>
        </div>
        <div className="cushion-bar-row">
          <span>Men (age 6+)</span>
          <div className="cushion-bar-track">
            <div className="cushion-bar-fill men" style={{ width: `${(88 / 289) * 100}%` }} />
          </div>
          <strong>88 min/day</strong>
        </div>
        <p>
          81.5% of women vs. 27.1% of men participate in unpaid domestic chores on a
          given day—a 3.3× time gap on top of outdoor or agricultural work.
        </p>
      </div>

      <div className="cushion-grid-block">
        <div className="cushion-kicker">Lowest state grid-adequacy proxies (CEA 2020–2023)</div>
        <div className="cushion-grid-pills">
          {lowestGrid.map((s) => (
            <button
              key={s.code}
              type="button"
              onClick={() => onSelect(s.name)}
            >
              <span>{s.name}</span>
              <b>{formatScore(s.adaptive_capacity)}</b>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
