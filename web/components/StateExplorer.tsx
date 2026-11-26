"use client";

import { useMemo, useState } from "react";
import { motion } from "motion/react";
import type { CompositeSpec, SnapshotMeta, StateRecord } from "@/lib/data";
import {
  formatNormalized,
  formatScore,
  getCompositeRank,
  getCompositeScore,
} from "@/lib/data";
import { InfoButton } from "@/components/ResearchSources";
import { SegmentedPillToggle } from "@/components/MotionPrimitives";

type Metric = "composite" | "exposure" | "sensitivity" | "adaptive_capacity" | "lfpr";

const SPEC_OPTIONS: { id: CompositeSpec; label: string }[] = [
  { id: "spec_a", label: "Baseline index" },
  { id: "spec_b", label: "Climate-only exposure" },
  { id: "no_ac", label: "Without grid proxy" },
];

interface StateExplorerProps {
  states: StateRecord[];
  selected: string;
  onSelect: (name: string) => void;
  onOpenProfile: (name: string) => void;
  specs?: SnapshotMeta["specs"];
  spec?: CompositeSpec;
  onSpecChange?: (spec: CompositeSpec) => void;
}

export default function StateExplorer({
  states,
  selected,
  onSelect,
  onOpenProfile,
  specs,
  spec: controlledSpec,
  onSpecChange,
}: StateExplorerProps) {
  const [metricId, setMetricId] = useState<Metric>("composite");
  const [internalSpec, setInternalSpec] = useState<CompositeSpec>("spec_a");
  const [query, setQuery] = useState("");
  const [compared, setCompared] = useState<string[]>([]);

  const activeSpec = controlledSpec ?? internalSpec;
  const setSpec = (next: CompositeSpec) => {
    if (onSpecChange) onSpecChange(next);
    else setInternalSpec(next);
  };

  const metrics = useMemo<
    {
      id: Metric;
      label: string;
      source: string;
      format: (s: StateRecord) => string;
      value: (s: StateRecord) => number | null;
    }[]
  >(
    () => [
      {
        id: "composite",
        label: "Provisional composite",
        source: "methodology",
        value: (s) => getCompositeScore(s, activeSpec),
        format: (s) => {
          const score = getCompositeScore(s, activeSpec);
          return score == null ? "—" : formatScore(score);
        },
      },
      {
        id: "exposure",
        label: "Heat & outdoor exposure",
        source: "methodology",
        value: (s) => s.exposure,
        format: (s) => formatScore(s.exposure),
      },
      {
        id: "sensitivity",
        label: "Unpaid-work sensitivity",
        source: "labour-indicators",
        value: (s) => s.sensitivity,
        format: (s) => formatScore(s.sensitivity),
      },
      {
        id: "adaptive_capacity",
        label: "Grid adequacy proxy",
        source: "adaptive-capacity",
        value: (s) => s.adaptive_capacity,
        format: (s) => formatScore(s.adaptive_capacity),
      },
      {
        id: "lfpr",
        label: "Women’s LFPR",
        source: "plfs",
        value: (s) => s.lfpr ?? null,
        format: (s) => (s.lfpr == null ? "—" : `${(s.lfpr * 100).toFixed(1)}%`),
      },
    ],
    [activeSpec]
  );

  const metric = metrics.find((m) => m.id === metricId) ?? metrics[0];

  const ranked = useMemo(
    () =>
      states
        .filter(
          (s) =>
            s.name.toLowerCase().includes(query.toLowerCase()) &&
            metric.value(s) != null
        )
        .sort((a, b) => metric.value(b)! - metric.value(a)!),
    [states, query, metric]
  );

  const showRankIntervals =
    metricId === "composite" &&
    activeSpec === "spec_a" &&
    ranked.some((s) => s.rank_lo_90 != null && s.rank_hi_90 != null);

  const columns = [
    ranked.slice(0, Math.ceil(ranked.length / 2)),
    ranked.slice(Math.ceil(ranked.length / 2)),
  ];

  const toggleCompare = (name: string) =>
    setCompared((curr) =>
      curr.includes(name)
        ? curr.filter((n) => n !== name)
        : curr.length < 3
          ? [...curr, name]
          : [curr[1], curr[2], name]
    );

  return (
    <section className="explorer-section" aria-labelledby="explorer-title">
      <div className="explorer-heading">
        <div>
          <div className="eyebrow">
            State explorer · {ranked.length} state records
            {metricId === "composite" && (
              <span className="provisional-badge">Provisional</span>
            )}
          </div>
          <h2 id="explorer-title">Where does the indicator sit?</h2>
          <p>
            Each dot is one state estimate. Read the full distribution, then
            select a state to update the map or open its profile.
          </p>
        </div>
        <label className="explorer-metric">
          Indicator
          <select
            className="control"
            value={metricId}
            onChange={(e) => setMetricId(e.target.value as Metric)}
          >
            {metrics.map((m) => (
              <option value={m.id} key={m.id}>
                {m.label}
              </option>
            ))}
          </select>
        </label>
      </div>

      {metricId === "composite" && (
        <div className="explorer-spec-bar">
          <SegmentedPillToggle
            options={SPEC_OPTIONS}
            value={activeSpec}
            onChange={setSpec}
            layoutId="explorer-spec-pill"
            ariaLabel="Composite specification"
          />
          {specs && (
            <div className="spec-summary-meta">
              <span>
                Rank agreement across tests: ρ = {specs.spearman_a_vs_b.toFixed(2)} (climate-only) ·
                ρ = {specs.spearman_a_vs_no_ac.toFixed(2)} (without grid proxy)
              </span>
              {activeSpec === "spec_a" && (
                <small>
                  Rank ranges show 90% uncertainty across{" "}
                  {specs.dirichlet_draws.toLocaleString("en-IN")} weighting tests
                </small>
              )}
            </div>
          )}
        </div>
      )}

      <div className="explorer-tools">
        <label className="explorer-search">
          <span className="sr-only">Search states</span>
          <input
            className="control"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Find a state or union territory"
          />
        </label>
        <div className="explorer-legend">
          {metricId === "composite" && !query.trim() && (
            <span className="quartile-tag">Top quartile (#1–#8)</span>
          )}
          <div className="explorer-legend-scale">
            <i />
            Lower <span />
            <i />
            Higher <span className="legend-sep">·</span>
            <InfoButton
              sourceId={metric.source}
              label={`Read ${metric.label.toLowerCase()} definition and source details`}
            />
          </div>
        </div>
      </div>

      {ranked.length === 0 && states.length > 0 ? (
        <div className="note-box">
          No states match the current filter or selected indicator.
        </div>
      ) : (
        <div
          className="distribution-grid"
          role="list"
          aria-label={`${metric.label} distribution by state`}
        >
          {columns.map((column, ci) => (
            <div className="distribution-column" key={ci}>
              {column.map((s, index) => {
                const val = metric.value(s)!;
                const position = Math.max(0, Math.min(100, val * 100));
                const checked = compared.includes(s.name);
                const displayRank =
                  metricId === "composite"
                    ? (getCompositeRank(s, activeSpec) ??
                      index + 1 + ci * Math.ceil(ranked.length / 2))
                    : index + 1 + ci * Math.ceil(ranked.length / 2);
                const hasInterval =
                  showRankIntervals && s.rank_lo_90 != null && s.rank_hi_90 != null;
                const isTopQuartile =
                  metricId === "composite" && !query.trim() && displayRank <= 8;
                const isQuartileBoundary =
                  metricId === "composite" && !query.trim() && displayRank === 8;
                const breakdownTitle = `Exposure ${formatScore(s.exposure)} · Sensitivity ${formatScore(s.sensitivity)} · Grid adequacy ${formatScore(s.adaptive_capacity)}`;
                return (
                  <motion.div
                    layout="position"
                    transition={{ type: "spring", stiffness: 380, damping: 34 }}
                    className={`distribution-row ${selected === s.name ? "is-selected" : ""} ${
                      showRankIntervals ? "has-interval" : ""
                    } ${isTopQuartile ? "is-top-quartile" : ""} ${
                      isQuartileBoundary ? "is-quartile-boundary" : ""
                    }`}
                    role="listitem"
                    key={s.code}
                  >
                    <button
                      type="button"
                      className="distribution-name"
                      onClick={() => onSelect(s.name)}
                      title={`${s.name} — ${breakdownTitle}`}
                    >
                      {s.name}
                      <small>{displayRank}</small>
                    </button>
                    <button
                      type="button"
                      className="distribution-plot"
                      onClick={() => onSelect(s.name)}
                      title={breakdownTitle}
                      aria-label={`${s.name}: ${metric.format(s)}${
                        hasInterval ? `, 90% rank interval ${s.rank_lo_90} to ${s.rank_hi_90}` : ""
                      }. Select state`}
                    >
                      <span className="distribution-line" />
                      <span
                        className="distribution-dot"
                        style={{ left: `${position}%` }}
                      />
                    </button>
                    <div className="distribution-value-wrap">
                      <strong
                        className="distribution-value"
                        title={val != null ? `Exact: ${formatNormalized(val)}` : undefined}
                      >
                        {metric.format(s)}
                      </strong>
                      {hasInterval && (
                        <span
                          className="rank-interval"
                          title="Likely rank range across 90% of weighting tests"
                        >
                          #{s.rank_lo_90}–{s.rank_hi_90}
                        </span>
                      )}
                    </div>
                    <label className="compare-check" title={`Compare ${s.name}`}>
                      <input
                        aria-label={`Compare ${s.name}`}
                        type="checkbox"
                        checked={checked}
                        onChange={() => toggleCompare(s.name)}
                      />
                      <span>+</span>
                    </label>
                  </motion.div>
                );
              })}
            </div>
          ))}
        </div>
      )}

      <div className={`explorer-axis ${showRankIntervals ? "has-interval" : ""}`}>
        <span>0</span>
        <span>
          {metricId === "lfpr"
            ? "Women’s LFPR"
            : metricId === "composite"
              ? "Provisional composite score · 0–1 (90% rank interval shown for Spec A)"
              : "Relative component score · 0–1"}
        </span>
        <span>{metricId === "lfpr" ? "100%" : "1"}</span>
      </div>

      {compared.length > 0 && (
        <div className="compare-strip">
          <div>
            <strong>Quick comparison</strong>
            <span>Up to three states · selected indicator: {metric.label}</span>
          </div>
          {compared.map((name) => {
            const s = states.find((row) => row.name === name);
            if (!s) return null;
            return (
              <button
                type="button"
                key={s.code}
                onClick={() => onOpenProfile(name)}
              >
                <span>{name}</span>
                <strong>{metric.format(s)}</strong>
                <i
                  style={{
                    width: `${Math.max(2, Math.min(100, (metric.value(s) ?? 0) * 100))}%`,
                  }}
                />
              </button>
            );
          })}
          <button
            type="button"
            className="clear-compare"
            onClick={() => setCompared([])}
          >
            Clear
          </button>
        </div>
      )}

      <div className="explorer-foot">
        <span>
          {metricId === "composite"
            ? "Provisional descriptive co-occurrence scores · not causal impacts"
            : "State-level estimates"}
        </span>
        {selected && (
          <button type="button" onClick={() => onOpenProfile(selected)}>
            Open {selected} profile ↗
          </button>
        )}
      </div>
    </section>
  );
}
