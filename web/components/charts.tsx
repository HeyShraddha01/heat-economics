"use client";

import { motion, useReducedMotion } from "motion/react";
import { linearSlopePerDecade, type HeatPoint } from "@/lib/data";

export function ComponentBar({
  label,
  value,
  color,
}: {
  label: string;
  value: number;
  color: string;
}) {
  if (!Number.isFinite(value)) return null;
  return (
    <div className="bar-row">
      <span className="bar-label">{label}</span>
      <div className="bar-track">
        <div
          className="bar-fill"
          style={{
            width: `${Math.max(0, Math.min(100, value * 100))}%`,
            background: color,
          }}
        />
      </div>
      <span style={{ fontSize: 12, width: 44, textAlign: "right" }}>
        {value.toFixed(2)}
      </span>
    </div>
  );
}

export function TrendChart({
  points,
  metric = "heat_days",
  unit = "days",
}: {
  points: HeatPoint[];
  metric?: "heat_days" | "warm_nights";
  unit?: string;
}) {
  const reduced = useReducedMotion();
  const valid = points.filter(
    (p): p is HeatPoint & Record<typeof metric, number> =>
      p[metric] != null && Number.isFinite(p[metric]),
  );
  if (!valid.length) {
    return (
      <p className="kpi-context">
        No {metric === "heat_days" ? "heat-day" : "warm-night"} observations
        available for this geography.
      </p>
    );
  }

  const isNight = metric === "warm_nights";
  const seriesKey = `${metric}-${valid.map((p) => `${p.year}:${p[metric]}`).join(",")}`;
  const strokeColor = isNight ? "var(--night-stroke)" : "var(--heat-4)";
  const dotColor = isNight ? "var(--night-dot)" : "var(--heat-5)";
  const gradId = isNight ? "trendAreaNight" : "trendAreaHeat";

  const avg = valid.reduce((sum, p) => sum + (p[metric] as number), 0) / valid.length;
  const latest = valid[valid.length - 1];
  const slopePerDecade = linearSlopePerDecade(points, metric);

  const w = 760;
  const h = 270;
  const left = 52;
  const right = 24;
  const top = 22;
  const bottom = 37;
  const max = Math.max(...valid.map((p) => p[metric] as number), 1);
  const step = Math.max(1, Math.ceil(max / 4));
  const ceiling = Math.ceil(max / step) * step;
  const firstYear = valid[0].year;
  const lastYear = valid[valid.length - 1].year;
  const x = (year: number) =>
    left + ((year - firstYear) * (w - left - right)) / Math.max(lastYear - firstYear, 1);
  const y = (v: number) => h - bottom - (v / ceiling) * (h - top - bottom);

  // OLS trend endpoints
  let trendLine: { x1: number; y1: number; x2: number; y2: number } | null = null;
  if (valid.length >= 2 && slopePerDecade != null) {
    const mx = valid.reduce((a, p) => a + p.year, 0) / valid.length;
    const my = avg;
    const slopePerYear = slopePerDecade / 10;
    const yStart = Math.max(0, Math.min(ceiling, my + slopePerYear * (firstYear - mx)));
    const yEnd = Math.max(0, Math.min(ceiling, my + slopePerYear * (lastYear - mx)));
    trendLine = {
      x1: x(firstYear),
      y1: y(yStart),
      x2: x(lastYear),
      y2: y(yEnd),
    };
  }

  const segments: string[] = [];
  const areaSegments: string[] = [];
  let segment = "";
  let firstInSeg: number | null = null;
  let lastInSeg: number | null = null;

  valid.forEach((p, i) => {
    if (i > 0 && p.year !== valid[i - 1].year + 1) {
      if (segment && firstInSeg != null && lastInSeg != null) {
        segments.push(segment);
        areaSegments.push(
          `${segment} L ${x(lastInSeg)} ${y(0)} L ${x(firstInSeg)} ${y(0)} Z`,
        );
      }
      segment = "";
      firstInSeg = null;
    }
    if (firstInSeg == null) firstInSeg = p.year;
    lastInSeg = p.year;
    segment += `${segment ? "L" : "M"} ${x(p.year)} ${y(p[metric] as number)} `;
  });
  if (segment && firstInSeg != null && lastInSeg != null) {
    segments.push(segment);
    areaSegments.push(
      `${segment} L ${x(lastInSeg)} ${y(0)} L ${x(firstInSeg)} ${y(0)} Z`,
    );
  }

  const slopeText =
    slopePerDecade == null
      ? null
      : `${slopePerDecade >= 0 ? "+" : "−"}${Math.abs(slopePerDecade).toFixed(0)} ${unit}/decade`;

  return (
    <div className="chart-wrap">
      <div className="trend-summary-bar">
        <span>
          {valid.length}-yr avg: <b>{Math.round(avg)} {unit}/yr</b>
        </span>
        <span>
          {latest.year}: <b>{latest[metric]} {unit}</b>
        </span>
        {slopeText && (
          <span className="trend-slope-chip" title="Simple linear trend across displayed years">
            {slopeText}
          </span>
        )}
      </div>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-label={`${metric === "heat_days" ? "Heat-index threshold days" : "Warm nights"} by year in ${unit}: average ${Math.round(avg)} per year, latest ${latest.year} value ${latest[metric]}`}
        style={{ width: "100%", height: "auto" }}
      >
        <defs>
          <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={strokeColor} stopOpacity="0.22" />
            <stop offset="100%" stopColor={strokeColor} stopOpacity="0.01" />
          </linearGradient>
        </defs>
        {[0, 1, 2, 3, 4].map((i) => {
          const value = (ceiling * i) / 4;
          return (
            <g key={i}>
              <line
                x1={left}
                x2={w - right}
                y1={y(value)}
                y2={y(value)}
                stroke="var(--line)"
              />
              <text
                x={left - 9}
                y={y(value) + 4}
                fill="var(--muted)"
                fontSize="11"
                textAnchor="end"
              >
                {Math.round(value)}
              </text>
            </g>
          );
        })}
        {areaSegments.map((path, i) => (
          <path key={`a-${i}`} d={path} fill={`url(#${gradId})`} />
        ))}
        {trendLine && (
          <line
            x1={trendLine.x1}
            y1={trendLine.y1}
            x2={trendLine.x2}
            y2={trendLine.y2}
            stroke={dotColor}
            strokeWidth="1.5"
            strokeDasharray="5 4"
            strokeOpacity="0.65"
          />
        )}
        {segments.map((path, i) => (
          <motion.path
            key={`${seriesKey}-${i}`}
            d={path}
            fill="none"
            stroke={strokeColor}
            strokeWidth="3"
            strokeLinejoin="round"
            strokeLinecap="round"
            initial={reduced ? { pathLength: 1 } : { pathLength: 0 }}
            animate={{ pathLength: 1 }}
            transition={{ duration: reduced ? 0 : 0.55, ease: [0.22, 1, 0.36, 1] }}
          />
        ))}
        {valid.map((p, i) => {
          const isLast = i === valid.length - 1;
          const cx = x(p.year);
          const cy = y(p[metric] as number);
          return (
            <g key={p.year}>
              <circle
                cx={cx}
                cy={cy}
                r={isLast ? 5.5 : 3.8}
                fill={isLast ? "var(--card)" : dotColor}
                stroke={dotColor}
                strokeWidth={isLast ? 2.5 : 0}
              />
              <title>
                {p.year}: {p[metric]} {unit}
              </title>
              {(valid.length < 8 || i % 2 === 0 || isLast) && (
                <text
                  x={cx}
                  y={h - 12}
                  fill="var(--muted)"
                  fontSize="11"
                  textAnchor="middle"
                >
                  {p.year}
                </text>
              )}
            </g>
          );
        })}
        <text
          x="15"
          y={h / 2}
          fill="var(--muted)"
          fontSize="11"
          textAnchor="middle"
          transform={`rotate(-90 15 ${h / 2})`}
        >
          {unit}
        </text>
      </svg>
    </div>
  );
}

export function DualHeatChart({
  points,
  stateName,
}: {
  points: HeatPoint[];
  stateName?: string;
}) {
  const reduced = useReducedMotion();
  const valid = points.filter(
    (p) =>
      (p.heat_days != null && Number.isFinite(p.heat_days)) ||
      (p.warm_nights != null && Number.isFinite(p.warm_nights)),
  );
  if (!valid.length) {
    return (
      <p className="kpi-context">
        No annual heat-day or warm-night observations available for this geography.
      </p>
    );
  }

  const dayVals = valid
    .map((p) => p.heat_days)
    .filter((v): v is number => v != null && Number.isFinite(v));
  const nightVals = valid
    .map((p) => p.warm_nights)
    .filter((v): v is number => v != null && Number.isFinite(v));
  const avgDays = dayVals.length ? dayVals.reduce((a, b) => a + b, 0) / dayVals.length : 0;
  const avgNights = nightVals.length
    ? nightVals.reduce((a, b) => a + b, 0) / nightVals.length
    : 0;

  const w = 860;
  const h = 300;
  const left = 54;
  const right = 28;
  const top = 24;
  const bottom = 38;
  const maxVal = Math.max(1, ...dayVals, ...nightVals);
  const step = Math.max(1, Math.ceil(maxVal / 4));
  const ceiling = Math.ceil(maxVal / step) * step;
  const firstYear = valid[0].year;
  const lastYear = valid[valid.length - 1].year;
  const x = (year: number) =>
    left + ((year - firstYear) * (w - left - right)) / Math.max(lastYear - firstYear, 1);
  const y = (v: number) => h - bottom - (v / ceiling) * (h - top - bottom);

  const buildPath = (key: "heat_days" | "warm_nights") => {
    const pts = valid.filter((p) => p[key] != null && Number.isFinite(p[key]));
    return pts
      .map((p, i) => `${i === 0 ? "M" : "L"} ${x(p.year)} ${y(p[key] as number)}`)
      .join(" ");
  };

  const dayPath = buildPath("heat_days");
  const nightPath = buildPath("warm_nights");
  const seriesKey = `dual-${stateName ?? "state"}-${valid.length}-${Math.round(avgDays)}-${Math.round(avgNights)}`;

  const regimeNote =
    Math.abs(avgDays - avgNights) < 8
      ? `Daytime heat days (${Math.round(avgDays)}/yr) and warm nights (${Math.round(avgNights)}/yr) occur at similar frequency.`
      : avgNights > avgDays
        ? `Warm nights (${Math.round(avgNights)}/yr) outnumber daytime danger-heat days (${Math.round(avgDays)}/yr).`
        : `Daytime danger-heat days (${Math.round(avgDays)}/yr) outnumber warm nights (${Math.round(avgNights)}/yr).`;

  return (
    <div className="chart-wrap">
      <div className="dual-legend-bar">
        <div className="dual-legend-items">
          <span className="dual-legend-item day">
            <i aria-hidden="true" />
            Danger-heat days (HI ≥ 41°C) · <b>{Math.round(avgDays)}/yr avg</b>
          </span>
          <span className="dual-legend-item night">
            <i aria-hidden="true" />
            Warm nights (Tmin ≥ 25°C) · <b>{Math.round(avgNights)}/yr avg</b>
          </span>
        </div>
        <span className="dual-regime-note">{regimeNote}</span>
      </div>
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-label={`Combined annual chart of danger-heat days (average ${Math.round(avgDays)} per year) and warm nights (average ${Math.round(avgNights)} per year) for ${stateName ?? "selected state"}`}
        style={{ width: "100%", height: "auto" }}
      >
        {[0, 1, 2, 3, 4].map((i) => {
          const val = (ceiling * i) / 4;
          return (
            <g key={i}>
              <line x1={left} x2={w - right} y1={y(val)} y2={y(val)} stroke="var(--line)" />
              <text x={left - 9} y={y(val) + 4} fill="var(--muted)" fontSize="11" textAnchor="end">
                {Math.round(val)}
              </text>
            </g>
          );
        })}

        {dayPath && (
          <motion.path
            key={`${seriesKey}-day`}
            d={dayPath}
            fill="none"
            stroke="var(--heat-4)"
            strokeWidth="3"
            strokeLinejoin="round"
            strokeLinecap="round"
            initial={reduced ? { pathLength: 1 } : { pathLength: 0 }}
            animate={{ pathLength: 1 }}
            transition={{ duration: reduced ? 0 : 0.55, ease: [0.22, 1, 0.36, 1] }}
          />
        )}
        {nightPath && (
          <motion.path
            key={`${seriesKey}-night`}
            d={nightPath}
            fill="none"
            stroke="var(--night-stroke)"
            strokeWidth="3"
            strokeLinejoin="round"
            strokeLinecap="round"
            initial={reduced ? { pathLength: 1 } : { pathLength: 0 }}
            animate={{ pathLength: 1 }}
            transition={{ duration: reduced ? 0 : 0.6, delay: reduced ? 0 : 0.08, ease: [0.22, 1, 0.36, 1] }}
          />
        )}

        {valid.map((p, i) => {
          const isLast = i === valid.length - 1;
          const cx = x(p.year);
          return (
            <g key={p.year}>
              {p.heat_days != null && (
                <circle
                  cx={cx}
                  cy={y(p.heat_days)}
                  r={isLast ? 5 : 3.5}
                  fill={isLast ? "var(--card)" : "var(--heat-5)"}
                  stroke="var(--heat-5)"
                  strokeWidth={isLast ? 2.4 : 0}
                >
                  <title>{p.year}: {p.heat_days} danger-heat days</title>
                </circle>
              )}
              {p.warm_nights != null && (
                <circle
                  cx={cx}
                  cy={y(p.warm_nights)}
                  r={isLast ? 5 : 3.5}
                  fill={isLast ? "var(--card)" : "var(--night-dot)"}
                  stroke="var(--night-dot)"
                  strokeWidth={isLast ? 2.4 : 0}
                >
                  <title>{p.year}: {p.warm_nights} warm nights</title>
                </circle>
              )}
              {(valid.length < 8 || i % 2 === 0 || isLast) && (
                <text x={cx} y={h - 12} fill="var(--muted)" fontSize="11" textAnchor="middle">
                  {p.year}
                </text>
              )}
            </g>
          );
        })}
        <text
          x="15"
          y={h / 2}
          fill="var(--muted)"
          fontSize="11"
          textAnchor="middle"
          transform={`rotate(-90 15 ${h / 2})`}
        >
          days or nights / yr
        </text>
      </svg>
    </div>
  );
}
