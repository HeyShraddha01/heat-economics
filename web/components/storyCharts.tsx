"use client";

import type { StateRecord } from "@/lib/data";

const meanDangerDays = (state: StateRecord) => {
  const points = state.heat_trend.filter((p): p is typeof p & { heat_days:number } => p.year >= 2015 && p.year <= 2025 && p.heat_days != null && Number.isFinite(p.heat_days));
  return points.length ? points.reduce((sum, p) => sum + p.heat_days, 0) / points.length : null;
};

export function HeatWorkRanking({ states, selected, onSelect }: { states: StateRecord[]; selected?: string; onSelect: (name: string) => void }) {
  const rows = states.map(state => ({ state, days: meanDangerDays(state) })).filter((row): row is { state: StateRecord & { outdoor_share: number }; days: number } => row.days != null && typeof row.state.outdoor_share === "number" && Number.isFinite(row.state.outdoor_share));
  if (!rows.length) return <p className="note-box">Heat and labour indicators are not available for this geography.</p>;
  const ranked = [...rows].sort((a,b)=>b.days-a.days);
  const top = ranked.slice(0,8);
  const max = Math.max(...top.map(row=>row.days));
  return <div className="heat-work-ranking" role="list" aria-label="Eight states with the highest mean annual heat-index threshold days">
    {top.map(({state,days},i)=><button type="button" role="listitem" key={state.code} className={`heat-rank-row${state.name===selected?" selected":""}`} onClick={()=>onSelect(state.name)} aria-label={`${state.name}, ranked ${i+1}: ${days.toFixed(0)} threshold days per year on average; women's outdoor-work share ${(state.outdoor_share*100).toFixed(0)} percent`}>
      <span className="heat-rank-number">{String(i+1).padStart(2,"0")}</span><span className="heat-rank-name">{state.name}</span><span className="heat-rank-bar-wrap"><i style={{width:`${days/max*100}%`}}/></span><strong className="heat-rank-value">{days.toFixed(0)}<small>days/yr</small></strong><span className="heat-rank-work">Women outdoors <b>{(state.outdoor_share*100).toFixed(0)}%</b></span>
    </button>)}
    <p className="chart-caption">Ranked by average days/year at modeled heat index ≥ 41°C, 2015–2025. The right column shows women’s outdoor-work share as context; it does not measure heat-caused work impacts.</p>
  </div>;
}

export function YearHeatSummary({ states, year, onSelect }: { states: StateRecord[]; year: number; onSelect: (name: string) => void }) {
  const rows = states.map(state=>({state,point:state.heat_trend.find(p=>p.year===year)})).filter(row=>row.point?.heat_days!=null).sort((a,b)=>(b.point?.heat_days??0)-(a.point?.heat_days??0));
  if (!rows.length) return <p className="note-box">No heat observations are available for {year}.</p>;
  const max = Math.max(...rows.map(row=>row.point?.heat_days??0));
  const min = Math.min(...rows.map(row=>row.point?.heat_days??0));
  const top = rows.slice(0,10);
  const median = [...rows].sort((a,b)=>(a.point?.heat_days??0)-(b.point?.heat_days??0))[Math.floor(rows.length/2)];
  return <div className="year-heat-summary"><div className="year-range-callout"><span>{year} state range</span><strong>{min}–{max}<small>days at HI ≥ 41°C</small></strong><span>State median <b>{median.point?.heat_days} days</b></span></div><div className="year-top-list" role="list" aria-label={`Ten states with highest heat days in ${year}`}>
    {top.map(({state,point},i)=>{const value=point?.heat_days??0;return <button type="button" role="listitem" key={state.code} className="year-top-row" onClick={()=>onSelect(state.name)}><span className="heat-rank-number">{String(i+1).padStart(2,"0")}</span><span className="heat-rank-name">{state.name}</span><span className="heat-rank-bar-wrap"><i style={{width:`${max?value/max*100:0}%`}}/></span><strong className="heat-rank-value">{value}<small>days</small></strong></button>})}
    </div><p className="chart-caption">Top 10 states by observed count. Zeros are shown as true observed values. Gray map areas mean an estimate or boundary is unavailable.</p></div>;
}

export function AnnualHeatBars({ state }: { state: StateRecord }) {
  const points = state.heat_trend;
  if (!points.length) return <p className="note-box">No annual heat series is available for {state.name}.</p>;
  const observedHeat = points.map(p=>p.heat_days).filter((value): value is number => value != null && Number.isFinite(value));
  const observedNights = points.map(p=>p.warm_nights).filter((value): value is number => value != null && Number.isFinite(value));
  const maxHeat = Math.max(1,...observedHeat);
  const maxNight = Math.max(1,...observedNights);
  return <div className="annual-heat-bars" role="img" aria-label={`Annual heat-index threshold days and 25 degree warm-night counts in ${state.name}`}>
    {points.map(p=><div className="annual-heat-year" key={p.year} title={`${p.year}: ${p.heat_days ?? "no observation"} heat-index days; ${p.warm_nights ?? "no observation"} warm nights`}>
      <span className="annual-count">{p.heat_days ?? "—"}</span><i className={`annual-bar heat-days-bar${p.heat_days == null ? " missing" : ""}`} style={p.heat_days == null ? undefined : {height:`${Math.max(2,p.heat_days/maxHeat*100)}%`}}/>
      <span className="annual-count night-count">{p.warm_nights ?? "—"}</span><i className={`annual-bar warm-night-bar${p.warm_nights == null ? " missing" : ""}`} style={p.warm_nights == null ? undefined : {height:`${Math.max(2,p.warm_nights/maxNight*100)}%`}}/>
      <small>{p.year}</small>
    </div>)}
  </div>;
}
