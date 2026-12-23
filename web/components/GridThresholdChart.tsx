"use client";

import { useMemo, useState } from "react";
import type { GridAnalysis, GridThresholdModel } from "@/lib/data";
import { InfoButton } from "@/components/ResearchSources";

interface GridThresholdChartProps {
  gridAnalysis?: GridAnalysis;
  selectedStateName?: string;
}

function modelKey(m: GridThresholdModel): string {
  return `${m.geo}::${m.basis}`;
}

function formatDemand(mw: number): string {
  if (!Number.isFinite(mw)) return "—";
  if (Math.abs(mw) >= 10000) return `${(mw / 1000).toFixed(1)} GW`;
  return `${Math.round(mw).toLocaleString("en-IN")} MW`;
}

function pointColor(tempC: number, tauC: number): string {
  if (tempC < tauC - 2) return "#167e79";
  if (tempC < tauC) return "#69b8aa";
  if (tempC < tauC + 4) return "#efa24f";
  return "#e9697c";
}

export default function GridThresholdChart({
  gridAnalysis,
  selectedStateName,
}: GridThresholdChartProps) {
  const models = useMemo(
    () => (Array.isArray(gridAnalysis?.models) ? gridAnalysis.models : []).filter(
      (model): model is GridThresholdModel => Boolean(
        model &&
        typeof model.geo === "string" &&
        typeof model.basis === "string" &&
        Number.isFinite(model.tau_c) &&
        Number.isFinite(model.slope_mw_per_c) &&
        Number.isFinite(model.intercept_mw) &&
        Array.isArray(model.points)
      ),
    ),
    [gridAnalysis],
  );
  const [chosenKey, setChosenKey] = useState<string>("");

  const activeModel = useMemo(() => {
    if (!models.length) return null;
    if (chosenKey) {
      const exact = models.find((m) => modelKey(m) === chosenKey);
      if (exact) return exact;
    }
    if (selectedStateName) {
      const stateMatch = models.find(
        (m) => m.geo.toLowerCase() === selectedStateName.toLowerCase()
      );
      if (stateMatch) return stateMatch;
    }
    return models[0];
  }, [models, chosenKey, selectedStateName]);

  const points = Array.isArray(activeModel?.points)
    ? activeModel.points.filter(
        (point) =>
          point != null &&
          Number.isFinite(point.temp_c) &&
          Number.isFinite(point.demand_mw),
      )
    : [];

  if (gridAnalysis?.status !== "computed") {
    const recon = gridAnalysis?.cea_reconciliation;
    return (
      <article className="grid-reconciliation-card">
        <div className="grid-scatter-head">
          <div>
            <div className="eyebrow">Demand–temperature sensitivity · Module A</div>
            <h3 className="compact-section-title">
              Electricity demand sensitivity to heat{" "}
              <InfoButton
                sourceId="grid-india"
                label="Read Grid-India daily report coverage and reconciliation details"
              />
            </h3>
            <p>
              Daily Grid-India power-supply reports have been reconciled against CEA
              monthly regional supply figures. Interactive temperature-threshold
              scatter plots are generated in the local pipeline from raw Grid-India
              daily workbooks, which are not bundled in this static web snapshot.
            </p>
          </div>
          <span className="provisional-badge">Reconciled · daily scatter local-only</span>
        </div>

        {recon && (
          <div className="grid-recon-metrics">
            <div className="grid-recon-stat">
              <small>CEA vs. Grid-India agreement</small>
              <strong>
                {recon.within_2pct}/{recon.eligible_region_months}
              </strong>
              <span>Region-months within ±2% ({recon.period})</span>
            </div>
            <div className="grid-recon-stat">
              <small>Missing 2025 Grid-India dates</small>
              <strong>{recon.missing_grid_india_dates_2025}</strong>
              <span>Daily report dates absent from local archive</span>
            </div>
            <div className="grid-recon-stat">
              <small>Provisional state-mirror vs. regional actual</small>
              <strong>ρ = {recon.state_vs_region_spearman.toFixed(3)}</strong>
              <span>Spearman correlation; state-series basis is unverified</span>
            </div>
          </div>
        )}

        <div className="grid-recon-foot">
          <span>
            Model specification: piecewise threshold above turning-point temperature τ
            (descriptive co-movement; does not establish household cooling demand).
          </span>
          <details className="researcher-note">
            <summary>For researchers reproducing locally</summary>
            <small>
              With local Grid-India and NASA POWER files in <code>data/raw/</code>, run{" "}
              <code>make grid-build &amp;&amp; make snapshot</code> to populate interactive
              threshold scatter plots automatically.
            </small>
          </details>
        </div>
      </article>
    );
  }

  if (!activeModel || points.length === 0) {
    return (
      <article className="grid-reconciliation-card" role="status">
        <div className="eyebrow">Demand–temperature sensitivity · Module A</div>
        <h3 className="compact-section-title">Electricity demand sensitivity to heat</h3>
        <p className="kpi-context">No threshold points available for this model.</p>
      </article>
    );
  }

  const pts = points;
  const temps = pts.map((p) => p.temp_c);
  const demands = pts.map((p) => p.demand_mw);
  const minT = Math.floor(Math.min(...temps, activeModel.tau_c) - 1);
  const maxT = Math.ceil(Math.max(...temps, activeModel.tau_c) + 1);
  const predictedMax =
    activeModel.intercept_mw +
    activeModel.slope_mw_per_c * Math.max(0, maxT - activeModel.tau_c);
  const minD = Math.max(0, Math.floor(Math.min(...demands, activeModel.intercept_mw) * 0.94));
  const maxD = Math.ceil(Math.max(...demands, predictedMax) * 1.05);

  const w = 760;
  const h = 310;
  const left = 68;
  const right = 22;
  const top = 26;
  const bottom = 44;

  const x = (t: number) =>
    left + ((t - minT) / Math.max(maxT - minT, 1)) * (w - left - right);
  const y = (d: number) =>
    h - bottom - ((d - minD) / Math.max(maxD - minD, 1)) * (h - top - bottom);

  const tauX = x(activeModel.tau_c);
  const flatStartX = x(minT);
  const flatY = y(activeModel.intercept_mw);
  const slopeEndX = x(maxT);
  const slopeEndY = y(predictedMax);

  const xTicks = [0, 1, 2, 3, 4, 5].map(
    (i) => minT + ((maxT - minT) * i) / 5
  );
  const yTicks = [0, 1, 2, 3, 4].map(
    (i) => minD + ((maxD - minD) * i) / 4
  );

  return (
    <article className="grid-scatter-card">
      <div className="grid-scatter-head">
        <div>
          <div className="eyebrow">Demand–temperature hinge fit · Module A</div>
          <h3 className="compact-section-title">
            {activeModel.geo} · Electricity demand vs. temperature{" "}
            <InfoButton
              sourceId="grid-india"
              label="Read Grid-India daily power supply position provenance"
            />
          </h3>
          <p>
            Observed daily observations with piecewise hinge fit{" "}
            <code>demand = α + β · max(T − τ, 0)</code>. Descriptive association above{" "}
            {activeModel.tau_c.toFixed(1)}°C; does not establish causal household load.
          </p>
        </div>
        {models.length > 1 && (
          <label className="grid-model-picker">
            <span>Geography &amp; basis</span>
            <select
              className="control"
              value={modelKey(activeModel)}
              onChange={(e) => setChosenKey(e.target.value)}
            >
              {models.map((m) => (
                <option key={modelKey(m)} value={modelKey(m)}>
                  {m.geo} ({m.basis === "day_max" ? "Day Tmax" : "Evening peak"})
                </option>
              ))}
            </select>
          </label>
        )}
      </div>

      <div className="grid-kpi-chips">
        <div className="grid-kpi-chip">
          <small>Threshold τ</small>
          <strong>{activeModel.tau_c.toFixed(1)}°C</strong>
        </div>
        <div className="grid-kpi-chip">
          <small>Slope above τ</small>
          <strong>+{activeModel.slope_mw_per_c.toFixed(1)} MW/°C</strong>
        </div>
        <div className="grid-kpi-chip">
          <small>Fit R²</small>
          <strong>{activeModel.r_squared.toFixed(3)}</strong>
        </div>
        <div className="grid-kpi-chip">
          <small>Sample</small>
          <strong>{activeModel.n_days} days</strong>
        </div>
        <div className="grid-kpi-chip">
          <small>Temperature basis</small>
          <strong>
            {activeModel.basis === "day_max" ? "Daytime Tmax" : "Night / evening peak"}
          </strong>
        </div>
      </div>

      <div className="chart-wrap">
        <svg
          viewBox={`0 0 ${w} ${h}`}
          role="img"
          aria-label={`Scatter plot of daily electricity demand versus temperature for ${activeModel.geo} with threshold at ${activeModel.tau_c.toFixed(1)} degrees Celsius`}
          style={{ width: "100%", height: "auto" }}
        >
          {/* Shaded heat-sensitive regime above tau */}
          <rect
            x={tauX}
            y={top}
            width={Math.max(0, w - right - tauX)}
            height={h - top - bottom}
            fill="var(--heat-5)"
            fillOpacity={0.07}
          />

          {/* Horizontal gridlines */}
          {yTicks.map((val, idx) => (
            <g key={idx}>
              <line
                x1={left}
                x2={w - right}
                y1={y(val)}
                y2={y(val)}
                stroke="var(--line)"
              />
              <text
                x={left - 9}
                y={y(val) + 4}
                fill="var(--muted)"
                fontSize="10"
                textAnchor="end"
              >
                {formatDemand(val)}
              </text>
            </g>
          ))}

          {/* X-axis ticks */}
          {xTicks.map((val, idx) => (
            <g key={idx}>
              <line
                x1={x(val)}
                x2={x(val)}
                y1={h - bottom}
                y2={h - bottom + 5}
                stroke="var(--line)"
              />
              <text
                x={x(val)}
                y={h - bottom + 19}
                fill="var(--muted)"
                fontSize="10"
                textAnchor="middle"
              >
                {val.toFixed(0)}°C
              </text>
            </g>
          ))}

          {/* Scatter points */}
          {pts.map((pt, idx) => (
            <circle
              key={idx}
              cx={x(pt.temp_c)}
              cy={y(pt.demand_mw)}
              r={3.2}
              fill={pointColor(pt.temp_c, activeModel.tau_c)}
              fillOpacity={0.72}
            >
              <title>
                {pt.temp_c.toFixed(1)}°C · {formatDemand(pt.demand_mw)}
              </title>
            </circle>
          ))}

          {/* Vertical dashed threshold line */}
          <line
            x1={tauX}
            x2={tauX}
            y1={top}
            y2={h - bottom}
            stroke="var(--focus)"
            strokeWidth={1.6}
            strokeDasharray="5 4"
          />

          {/* Tau pill label */}
          <rect
            x={Math.min(w - right - 94, Math.max(left + 4, tauX - 44))}
            y={top + 4}
            width={88}
            height={20}
            rx={10}
            fill="var(--card)"
            stroke="var(--focus)"
            strokeWidth={1}
          />
          <text
            x={Math.min(w - right - 50, Math.max(left + 48, tauX))}
            y={top + 17}
            fill="var(--ink)"
            fontSize="10"
            fontWeight="700"
            textAnchor="middle"
          >
            τ = {activeModel.tau_c.toFixed(1)}°C
          </text>

          {/* Fitted piecewise hinge line */}
          <path
            d={`M ${flatStartX} ${flatY} L ${tauX} ${flatY} L ${slopeEndX} ${slopeEndY}`}
            fill="none"
            stroke="var(--ink)"
            strokeWidth={2.5}
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          {/* Axis labels */}
          <text
            x={(left + w - right) / 2}
            y={h - 6}
            fill="var(--muted)"
            fontSize="11"
            textAnchor="middle"
          >
            Temperature (°C)
          </text>
          <text
            x={16}
            y={(top + h - bottom) / 2}
            fill="var(--muted)"
            fontSize="11"
            textAnchor="middle"
            transform={`rotate(-90 16 ${(top + h - bottom) / 2})`}
          >
            Electricity demand
          </text>
        </svg>
      </div>
    </article>
  );
}
