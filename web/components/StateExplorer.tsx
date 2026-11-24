"use client";

import { useMemo, useState } from "react";
import type { StateRecord } from "@/lib/data";
import { formatNormalized } from "@/lib/data";
import { InfoButton } from "@/components/ResearchSources";

type Metric = "exposure" | "sensitivity" | "adaptive_capacity" | "lfpr";
const metrics: { id: Metric; label: string; source: string; format: (s: StateRecord) => string; value: (s: StateRecord) => number | null }[] = [
  { id: "exposure", label: "Exposure", source: "methodology", value: s => s.exposure, format: s => formatNormalized(s.exposure) },
  { id: "sensitivity", label: "Sensitivity", source: "labour-indicators", value: s => s.sensitivity, format: s => formatNormalized(s.sensitivity) },
  { id: "adaptive_capacity", label: "Adaptive capacity", source: "adaptive-capacity", value: s => s.adaptive_capacity, format: s => formatNormalized(s.adaptive_capacity) },
  { id: "lfpr", label: "Women’s LFPR", source: "plfs", value: s => s.lfpr ?? null, format: s => s.lfpr == null ? "—" : `${(s.lfpr * 100).toFixed(1)}%` },
];

export default function StateExplorer({ states, selected, onSelect, onOpenProfile }: { states: StateRecord[]; selected: string; onSelect: (name: string) => void; onOpenProfile: (name: string) => void }) {
  const [metricId, setMetricId] = useState<Metric>("exposure");
  const [query, setQuery] = useState("");
  const [compared, setCompared] = useState<string[]>([]);
  const metric = metrics.find(m => m.id === metricId)!;
  const ranked = useMemo(() => states.filter(s => s.name.toLowerCase().includes(query.toLowerCase()) && metric.value(s) != null).sort((a,b) => metric.value(b)! - metric.value(a)!), [states, query, metric]);
  const columns = [ranked.slice(0, Math.ceil(ranked.length / 2)), ranked.slice(Math.ceil(ranked.length / 2))];
  const toggleCompare = (name: string) => setCompared(curr => curr.includes(name) ? curr.filter(n => n !== name) : curr.length < 3 ? [...curr, name] : [curr[1], curr[2], name]);
  return <section className="explorer-section" aria-labelledby="explorer-title">
    <div className="explorer-heading"><div><div className="eyebrow">State explorer · {ranked.length} state records</div><h2 id="explorer-title">Where does the indicator sit?</h2><p>Each dot is one state estimate. Read the full distribution, then select a state to update the map or open its profile.</p></div><label className="explorer-metric">Indicator<select className="control" value={metricId} onChange={e => setMetricId(e.target.value as Metric)}>{metrics.map(m => <option value={m.id} key={m.id}>{m.label}</option>)}</select></label></div>
    <div className="explorer-tools"><label className="explorer-search"><span className="sr-only">Search states</span><input className="control" value={query} onChange={e => setQuery(e.target.value)} placeholder="Find a state or union territory"/></label><div className="explorer-legend"><i/>Lower <span/><i/>Higher <span className="legend-sep">·</span><InfoButton sourceId={metric.source} label={`Read ${metric.label.toLowerCase()} definition and source details`}/></div></div>
    <div className="distribution-grid" role="list" aria-label={`${metric.label} distribution by state`}>{columns.map((column, ci) => <div className="distribution-column" key={ci}>{column.map((s, index) => { const val = metric.value(s)!; const position = Math.max(0, Math.min(100, val * 100)); const checked = compared.includes(s.name); return <div className={`distribution-row ${selected === s.name ? "is-selected" : ""}`} role="listitem" key={s.code}>
      <button className="distribution-name" onClick={() => onSelect(s.name)} title={`Select ${s.name}`}>{s.name}<small>{index + 1 + ci * Math.ceil(ranked.length / 2)}</small></button>
      <button className="distribution-plot" onClick={() => onSelect(s.name)} aria-label={`${s.name}: ${metric.format(s)}. Select state`}><span className="distribution-line"/><span className="distribution-dot" style={{ left: `${position}%` }}/></button>
      <strong className="distribution-value">{metric.format(s)}</strong>
      <label className="compare-check" title={`Compare ${s.name}`}><input aria-label={`Compare ${s.name}`} type="checkbox" checked={checked} onChange={() => toggleCompare(s.name)}/><span>+</span></label>
    </div>})}</div>)}</div>
    <div className="explorer-axis"><span>0</span><span>{metricId === "lfpr" ? "Women’s LFPR" : "Relative component score · 0–1"}</span><span>{metricId === "lfpr" ? "100%" : "1"}</span></div>
    {compared.length > 0 && <div className="compare-strip"><div><strong>Quick comparison</strong><span>Up to three states · selected indicator: {metric.label}</span></div>{compared.map(name => { const s = states.find(row => row.name === name)!; return <button key={s.code} onClick={() => onOpenProfile(name)}><span>{name}</span><strong>{metric.format(s)}</strong><i style={{ width: `${Math.max(2, Math.min(100, (metric.value(s) ?? 0) * 100))}%` }}/></button>})}<button className="clear-compare" onClick={() => setCompared([])}>Clear</button></div>}
    <div className="explorer-foot"><span>State-level estimates</span>{selected && <button onClick={() => onOpenProfile(selected)}>Open {selected} profile ↗</button>}</div>
  </section>;
}
