"use client";

import { useEffect, useMemo, useState } from "react";
import Nav from "@/components/Nav";
import { formatNormalized, loadSnapshot, type Snapshot, type StateRecord } from "@/lib/data";
import { TrendChart } from "@/components/charts";
import { InfoButton } from "@/components/ResearchSources";
import { notifyStateParamChange } from "@/lib/url";

const componentInfo=[
  {key:"exposure",name:"Exposure",color:"var(--dim-e)",definition:"Heat conditions combined with women’s outdoor-work share.",source:"methodology"},
  {key:"sensitivity",name:"Sensitivity",color:"var(--dim-s)",definition:"Women’s unpaid-helper share, used as a labour sensitivity indicator.",source:"labour-indicators"},
  {key:"adaptive_capacity",name:"Adaptive capacity",color:"var(--dim-a)",definition:"Assumes stronger grid adequacy supports coping with heat.",source:"adaptive-capacity"},
] as const;

const formatCapacity = (value: number) => value.toFixed(6);

export default function StateProfile(){
  const [snap,setSnap]=useState<Snapshot|null>(null);const [name,setName]=useState("");const [compare,setCompare]=useState<string[]>([]);const [compareQuery,setCompareQuery]=useState("");
  useEffect(()=>{const sync=()=>setName(new URLSearchParams(window.location.search).get("state")??"");sync();window.addEventListener("popstate",sync);return()=>window.removeEventListener("popstate",sync)},[]);
  useEffect(()=>{loadSnapshot().then(data=>{setSnap(data);const selected=new URLSearchParams(window.location.search).get("state")??data.states[0]?.name??"";setName(selected);setCompare(selected?[selected]:[]) }).catch(console.error)},[]);
  const state=snap?.states.find(s=>s.name===name)??snap?.states[0];
  const choose=(value:string)=>{setName(value);const url=new URL(window.location.href);url.searchParams.set("state",value);window.history.pushState({},"",url);notifyStateParamChange();setCompare(current=>current.includes(value)?current:[...current.slice(-1),value])};
  const comparison=useMemo(()=>snap?.states.filter(s=>compare.includes(s.name))??[],[snap,compare]);
  const compareRows: {label:string;value:(s:StateRecord)=>string}[]=[
    {label:"Exposure",value:s=>formatNormalized(s.exposure)},
    {label:"Sensitivity",value:s=>formatNormalized(s.sensitivity)},
    {label:"Adaptive capacity",value:s=>formatCapacity(s.adaptive_capacity)},
    {label:"Highest annual mean Tmax",value:s=>s.max_annual_tmax_c!=null?`${s.max_annual_tmax_c}°C`:"—"},
    {label:"Female LFPR",value:s=>s.lfpr!=null?`${(s.lfpr*100).toFixed(1)}%`:"—"},
    {label:"Evidence status",value:s=>s.reliability??"—"},
  ];
  const toggleCompare=(value:string)=>setCompare(curr=>curr.includes(value)?curr.filter(v=>v!==value):curr.length<3?[...curr,value]:curr);
  const compareOptions=snap?.states.filter(s=>s.name.toLowerCase().includes(compareQuery.toLowerCase())).slice(0,10)??[];
  return <><Nav/><main className="container page editorial-page">
    <section className="page-heading"><div><div className="eyebrow">State research profile · India</div><h1>{state?.name??"Select a state"}</h1><p>Read the state estimate alongside the climate and labour indicators that inform it.</p></div><label className="state-picker"><span>Explore a state</span><select className="control" value={state?.name??""} onChange={e=>choose(e.target.value)}>{snap?.states.map(s=><option key={s.code} value={s.name}>{s.name}</option>)}</select></label></section>
    <section className="profile-summary">
      <article className="profile-summary-item"><span className="summary-mark heat-mark">°</span><div><small>Highest annual mean Tmax</small><strong>{state?.max_annual_tmax_c!=null?`${state.max_annual_tmax_c.toFixed(1)}°C`:"—"}</strong><span>NASA POWER · 2015–2025</span></div></article>
      <article className="profile-summary-item"><span className="summary-mark work-mark">↗</span><div><small>Women’s LFPR</small><strong>{state?.lfpr!=null?`${(state.lfpr*100).toFixed(1)}%`:"—"}</strong><span>PLFS state estimate</span></div></article>
    </section>
    <section className="section-intro"><div><div className="eyebrow">01 · Index anatomy</div><h2>Three component measures</h2></div><p>State-level exposure, sensitivity and adaptive capacity.</p></section>
    <section className="component-grid">{componentInfo.map(info=>{const value=state?.[info.key];const displayValue=value==null?"—":info.key==="adaptive_capacity"?formatCapacity(value):formatNormalized(value);const detail=info.key==="sensitivity"&&state?(state.unpaid_helper_share==null?"Unpaid-helper share · —":`Unpaid-helper share · ${(state.unpaid_helper_share*100).toFixed(4)}%${value===0?" · lowest relative score":""}`):"State-relative score · 0–1";return <article className="component-panel" key={info.key} style={{"--component-color":info.color} as React.CSSProperties}><div className="component-title"><span className="component-title-label">{info.name}<InfoButton sourceId={info.source} label={`Read ${info.name.toLowerCase()} definition and sources`}/></span><strong>{displayValue}</strong></div><div className="component-rail"><i style={{width:`${Math.max(0,Math.min(100,(value??0)*100))}%`}}/></div><p>{info.definition}</p><small>{detail}</small></article>})}</section>
    <section className="section-intro"><div><div className="eyebrow">02 · Climate record</div><h2 className="compact-section-title">Heat through the years <InfoButton sourceId="nasa-power" label="Read climate source details"/></h2></div><p>Annual climate observations for {state?.name??"the selected state"}.</p></section>
    <section className="trend-grid">
      <article className="chart-panel"><div className="panel-heading"><div><h3>Heat-index threshold days</h3><p>Heat index ≥ 41°C · days per year</p></div><span className="chart-unit">DAYS / YEAR</span></div>{state&&<TrendChart points={state.heat_trend} metric="heat_days" unit="days"/>}</article>
      <article className="chart-panel"><div className="panel-heading"><div><h3 className="chart-title-with-info">Warm-night sensitivity <InfoButton sourceId="warm-night-threshold" label="Read why the 25°C threshold is used"/></h3><p>Minimum temperature ≥ 25°C · nights per year</p></div><span className="chart-unit">NIGHTS / YEAR</span></div>{state&&<TrendChart points={state.heat_trend} metric="warm_nights" unit="nights"/>}</article>
    </section>
    <section className="section-intro"><div><div className="eyebrow">03 · Women’s work</div><h2 className="compact-section-title">Labour context <InfoButton sourceId="labour-indicators" label="Read labour indicator definitions and sources"/></h2></div><p>Women’s work indicators for {state?.name??"the selected state"}.</p></section>
    <section className="labour-grid"><article><small>Female labour force participation</small><strong>{state?.lfpr!=null?`${(state.lfpr*100).toFixed(1)}%`:"—"}</strong><p>Women age 15+.</p></article><article><small>Outdoor-work share</small><strong>{state?.outdoor_share!=null?`${(state.outdoor_share*100).toFixed(1)}%`:"—"}</strong><p>Employed women in selected outdoor-work categories.</p></article><article><small>Unpaid-helper share</small><strong>{state?.unpaid_helper_share!=null?`${(state.unpaid_helper_share*100).toFixed(1)}%`:"—"}</strong><p>Employed women classified as unpaid family helpers.</p></article></section>
    <section className="compare-section"><div className="section-intro"><div><div className="eyebrow">04 · State comparison</div><h2>Compare the evidence</h2></div><p>Compare indicators across up to three states.</p></div><details className="compare-picker"><summary>Choose states · {comparison.length} selected</summary><div className="compare-picker-content"><input className="control" aria-label="Search states" placeholder="Search states" value={compareQuery} onChange={e=>setCompareQuery(e.target.value)}/><div>{compareOptions.map(s=><label key={s.code}><input type="checkbox" checked={compare.includes(s.name)} disabled={!compare.includes(s.name)&&compare.length>=3} onChange={()=>toggleCompare(s.name)}/>{s.name}</label>)}</div><small>Search to find a state. Select up to three.</small></div></details>{comparison.length?<div className="compare-state-grid">{comparison.map(s=><article className="compare-state-card" key={s.code}><h3>{s.name}</h3>{compareRows.map(row=><div className="context-row" key={row.label}><span>{row.label}</span><b>{row.value(s)}</b></div>)}</article>)}</div>:<div className="note-box">Choose a state to compare its indicators.</div>}</section>
  </main></>;
}
