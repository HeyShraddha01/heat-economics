"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import Nav from "@/components/Nav";
import HeatMap from "@/components/HeatMap";
import StateExplorer from "@/components/StateExplorer";
import DistrictMap from "@/components/DistrictMap";
import HeatWorkArtwork from "@/components/HeatWorkArtwork";
import { loadSnapshot, loadDistrictSnapshot, type Snapshot, type DistrictMetric, type DistrictSnapshot, formatNormalized } from "@/lib/data";
import { notifyStateParamChange } from "@/lib/url";
import { InfoButton } from "@/components/ResearchSources";

export default function Overview() {
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [districtSnapshot, setDistrictSnapshot] = useState<DistrictSnapshot | null>(null);
  const [selected, setSelected] = useState("");
  const [mapLevel, setMapLevel] = useState<"state" | "district">("district");
  const [metric, setMetric] = useState<"exposure" | "sensitivity" | "adaptive_capacity">("exposure");
  const [districtMetric, setDistrictMetric] = useState<DistrictMetric>("exposure");
  useEffect(() => { loadSnapshot().then(data => { setSnapshot(data); setSelected(new URLSearchParams(location.search).get("state") ?? data.states[0]?.name ?? ""); }).catch(console.error); }, []);
  useEffect(() => { if (mapLevel === "district" && !districtSnapshot) loadDistrictSnapshot().then(setDistrictSnapshot).catch(console.error); }, [mapLevel, districtSnapshot]);
  const states = useMemo(() => snapshot?.states ?? [], [snapshot]);
  const selectedState = states.find(s => s.name === selected);
  const metricLabels = { exposure: "Exposure", sensitivity: "Sensitivity", adaptive_capacity: "Adaptive capacity" };
  const districtMetricLabels: Record<DistrictMetric, string> = { exposure: "Exposure", sensitivity: "Sensitivity", lfpr: "Women’s LFPR", heat_days: "Heat-index days", warm_nights: "25°C nights" };
  const values = useMemo(() => Object.fromEntries(states.map(s => [s.name, s[metric]])), [states, metric]);
  const districtValues = useMemo(() => Object.fromEntries(Object.entries(districtSnapshot?.districts ?? {}).map(([key, row]) => [key, row[districtMetric]])), [districtSnapshot, districtMetric]);
  const highest = [...states].sort((a,b) => b.exposure-a.exposure)[0];
  const details = Object.fromEntries(states.map(s => [s.name, { lfpr: s.lfpr, reliability: s.reliability }]));
  const selectState = (name: string) => { setSelected(name); const url = new URL(location.href); if (name) url.searchParams.set("state", name); else url.searchParams.delete("state"); history.replaceState({}, "", url); notifyStateParamChange(); };
  const selectDistrictState = (name: string) => { const match = states.find(state => state.name.toLowerCase().replace(/[^a-z0-9]/g, "") === name.toLowerCase().replace(/[^a-z0-9]/g, "")); if (match) selectState(match.name); };
  const formatDistrictValue = (value: number) => districtMetric === "lfpr" ? `${(value * 100).toFixed(1)}%` : districtMetric === "heat_days" || districtMetric === "warm_nights" ? value.toFixed(0) : value.toFixed(2);
  const goProfile = (name: string) => { location.href = `/state?state=${encodeURIComponent(name)}`; };
  const allValues = states.map(s => s[metric]).filter(Number.isFinite);
  return <><Nav/><main className="container page overview-dashboard">
    <header className="dashboard-title story-hero">
      <div className="story-hero-copy">
        <div className="eyebrow">Heat exposure × women’s work · India</div>
        <h1>Where does heat meet women’s work?</h1>
        <p>See heat exposure alongside the outdoor and unpaid work women do.</p>
        <div className="story-periods"><span><i className="period-dot climate-dot"/>Climate · 2015–2025</span><span><i className="period-dot work-dot"/>Women’s work · PLFS 2025</span></div>
      </div>
      <div className="story-art-wrap"><HeatWorkArtwork/></div>
    </header>
    <section className="overview-filter panel story-filters"><label>Explore a geography<select className="control" value={selected} onChange={e=>selectState(e.target.value)}><option value="">All India</option>{states.map(s=><option key={s.code}>{s.name}</option>)}</select></label><div className="overview-coverage"><small>Climate evidence</small><span>Annual observations · 2015–2025</span></div><div className="overview-coverage"><small>Work evidence</small><span>PLFS state estimates · 2025</span></div></section>
    <section className="overview-main-grid story-map-grid"><article className="panel overview-map-panel"><div className="overview-map-heading"><div><div className="eyebrow map-eyebrow">The heat landscape</div><h2 className="compact-section-title">{mapLevel === "state" ? `${metricLabels[metric]} by state` : `${districtMetricLabels[districtMetric]} by district`} <InfoButton sourceId="district-boundaries" label="Read map source and coverage details"/></h2><p>Choose an area; the women’s work context follows the selected state.</p></div><div className="map-controls"><label>Map level<select className="control" value={mapLevel} onChange={e=>setMapLevel(e.target.value as typeof mapLevel)}><option value="state">States</option><option value="district">Districts</option></select></label><label>Map metric{mapLevel === "state" ? <select className="control" value={metric} onChange={e=>setMetric(e.target.value as typeof metric)}>{Object.entries(metricLabels).map(([key,label])=><option value={key} key={key}>{label}</option>)}</select> : <select className="control" value={districtMetric} onChange={e=>setDistrictMetric(e.target.value as DistrictMetric)}>{Object.entries(districtMetricLabels).map(([key,label])=><option value={key} key={key}>{label}</option>)}</select>}</label></div></div><div className="map-selected-label">{selected || "All India"}</div>{mapLevel === "state" ? <HeatMap values={values} details={details} onSelect={selectState} metricLabel={metricLabels[metric]}/> : <DistrictMap values={districtValues} metricLabel={districtMetricLabels[districtMetric]} formatValue={formatDistrictValue} onSelectState={selectDistrictState}/>}</article>
    <aside className="overview-side story-work-panel"><article className="panel labour-panel"><div className="labour-heading"><div><div className="eyebrow work-eyebrow">The work behind the map</div><h2>Women’s work, often overlooked</h2></div><InfoButton sourceId="labour-indicators" label="Read labour indicator definitions and sources"/></div><p>{selectedState ? `${selectedState.name} · PLFS 2025` : "Choose a state to see its work indicators."}</p>{selectedState ? <><div className="work-lfpr"><span>Women’s labour force participation</span><strong>{selectedState.lfpr == null ? "—" : `${(selectedState.lfpr*100).toFixed(1)}%`}</strong></div><div className="work-share-list"><div className="work-share-item"><div><span>Outdoor-work share</span><b>{selectedState.outdoor_share == null ? "—" : `${(selectedState.outdoor_share*100).toFixed(1)}%`}</b></div><i aria-hidden="true"><i style={{width:`${Math.max(0,Math.min(100,(selectedState.outdoor_share??0)*100))}%`}}/></i></div><div className="work-share-item unpaid"><div><span>Unpaid-helper share</span><b>{selectedState.unpaid_helper_share == null ? "—" : `${(selectedState.unpaid_helper_share*100).toFixed(1)}%`}</b></div><i aria-hidden="true"><i style={{width:`${Math.max(0,Math.min(100,(selectedState.unpaid_helper_share??0)*100))}%`}}/></i></div></div><div className="work-status"><span>PLFS estimate</span><b>{selectedState.reliability ?? "—"}</b></div></> : <div className="note-box">Choose a state to view its women’s work indicators.</div>}</article></aside></section>
    <section className="overview-kpis story-snapshot"><article className="kpi-card kpi-teal"><span>States with estimates</span><strong>{states.length || "—"}</strong><small>State-level coverage</small></article><article className="kpi-card kpi-purple"><span>Women’s LFPR · India</span><strong>40.0%</strong><small>Age 15+ · usual status <InfoButton sourceId="plfs" label="Read PLFS source and benchmark details"/></small></article><article className="kpi-card kpi-red"><span>Highest state exposure</span><strong>{highest ? formatNormalized(highest.exposure) : "—"}</strong><small>{highest?.name ?? ""} · relative measure</small></article></section>
    <StateExplorer states={states} selected={selected} onSelect={selectState} onOpenProfile={goProfile}/>
    <section className="overview-footnote"><span>Data snapshot · {snapshot?.meta.generated_on ?? "—"} · Climate 2015–2025 · PLFS 2025 <InfoButton sourceId="methodology" label="Read data periods and calculation details"/></span><Link href="/state">Open state profile ↗</Link></section>
    {selectedState && <div className="overview-selected-detail" aria-live="polite"><strong>{selectedState.name}</strong><span>Exposure {formatNormalized(selectedState.exposure)} · Sensitivity {formatNormalized(selectedState.sensitivity)} · Adaptive capacity {formatNormalized(selectedState.adaptive_capacity)}</span></div>}
    <div className="overview-scale-extent" aria-hidden="true">{allValues.length ? `${formatNormalized(Math.min(...allValues))}–${formatNormalized(Math.max(...allValues))}` : ""}</div>
  </main></>;
}
