"use client";

import { useEffect, useState } from "react";
import Nav from "@/components/Nav";
import { TrendChart } from "@/components/charts";
import { loadSnapshot, type Snapshot } from "@/lib/data";
import { InfoButton } from "@/components/ResearchSources";
import { notifyStateParamChange } from "@/lib/url";

export default function HeatAndGrid(){
  const [snap,setSnap]=useState<Snapshot|null>(null);const [requested,setRequested]=useState("");
  useEffect(()=>{const sync=()=>setRequested(new URLSearchParams(window.location.search).get("state")??"");sync();window.addEventListener("popstate",sync);return()=>window.removeEventListener("popstate",sync)},[]);
  useEffect(()=>{loadSnapshot().then(setSnap).catch(console.error)},[]);
  const state=snap?.states.find(s=>s.name===requested)??snap?.states[0];
  const choose=(name:string)=>{const u=new URL(window.location.href);u.searchParams.set("state",name);window.history.pushState({},"",u);notifyStateParamChange();setRequested(name);};
  return <><Nav/><main className="container page editorial-page">
    <section className="page-heading"><div><div className="eyebrow">Climate evidence · Module A</div><h1>Annual heat patterns</h1><p>Annual heat indicators for {state?.name??"the selected state"}.</p></div><label className="state-picker"><span>Selected state</span><select className="control" value={state?.name??""} onChange={e=>choose(e.target.value)}>{snap?.states.map(s=><option key={s.code} value={s.name}>{s.name}</option>)}</select></label></section>
    <section className="heat-summary"><div><span>Geography</span><strong>{state?.name??"—"}</strong></div><div><span>Climate period</span><strong>{state?.heat_trend[0]?.year??"—"}–{state?.heat_trend.at(-1)?.year??"—"}</strong></div><div><span>Source</span><strong>NASA POWER</strong><InfoButton sourceId="nasa-power" label="Read NASA POWER source and processing details"/></div></section>
    <section className="trend-grid heat-trends"><article className="chart-panel"><div className="panel-heading"><div><h3 className="chart-title-with-info">Danger-threshold days <InfoButton sourceId="nasa-power" label="Read heat-index definition and source"/></h3><p>Heat index ≥ 41°C · days per year</p></div><span className="chart-unit">DAYS / YEAR</span></div>{state&&<TrendChart points={state.heat_trend} metric="heat_days" unit="days"/>}</article><article className="chart-panel"><div className="panel-heading"><div><h3 className="chart-title-with-info">Warm-night sensitivity <InfoButton sourceId="warm-night-threshold" label="Read why the 25°C threshold is used"/></h3><p>Minimum temperature ≥ 25°C · nights per year</p></div><span className="chart-unit">NIGHTS / YEAR</span></div>{state&&<TrendChart points={state.heat_trend} metric="warm_nights" unit="nights"/>}</article></section>
  </main></>;
}
