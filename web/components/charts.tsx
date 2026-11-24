import type { HeatPoint } from "@/lib/data";

export function ComponentBar({label,value,color}:{label:string;value:number;color:string}){if(!Number.isFinite(value))return null;return <div className="bar-row"><span className="bar-label">{label}</span><div className="bar-track"><div className="bar-fill" style={{width:`${Math.max(0,Math.min(100,value*100))}%`,background:color}}/></div><span style={{fontSize:12,width:44,textAlign:"right"}}>{value.toFixed(3)}</span></div>}

export function TrendChart({points,metric="heat_days",unit="days"}:{points:HeatPoint[];metric?:"heat_days"|"warm_nights";unit?:string}){
  const valid=points.filter((p): p is HeatPoint & Record<typeof metric, number>=>p[metric] != null && Number.isFinite(p[metric]));if(!valid.length)return <p className="kpi-context">No {metric==="heat_days"?"heat-day":"warm-night"} observations available for this geography.</p>;
  const w=760,h=270,left=52,right=18,top=18,bottom=37;const max=Math.max(...valid.map(p=>p[metric] as number),1);const step=Math.max(1,Math.ceil(max/4));const ceiling=Math.ceil(max/step)*step;
  const firstYear=valid[0].year,lastYear=valid[valid.length-1].year;const x=(year:number)=>left+(year-firstYear)*(w-left-right)/Math.max(lastYear-firstYear,1);const y=(v:number)=>h-bottom-v/ceiling*(h-top-bottom);const segments:string[]=[];let segment="";valid.forEach((p,i)=>{if(i>0&&p.year!==valid[i-1].year+1){if(segment)segments.push(segment);segment=""}segment+=`${segment?"L":"M"} ${x(p.year)} ${y(p[metric] as number)} `});if(segment)segments.push(segment);
  return <div className="chart-wrap"><svg viewBox={`0 0 ${w} ${h}`} role="img" aria-label={`${metric} by year in ${unit}`} style={{width:"100%",height:"auto"}}>
    {[0,1,2,3,4].map(i=>{const value=ceiling*i/4;return <g key={i}><line x1={left} x2={w-right} y1={y(value)} y2={y(value)} stroke="var(--line)"/><text x={left-9} y={y(value)+4} fill="var(--muted)" fontSize="11" textAnchor="end">{Math.round(value)}</text></g>})}
    {segments.map((path,i)=><path key={i} d={path} fill="none" stroke="var(--heat-4)" strokeWidth="3" strokeLinejoin="round" strokeLinecap="round"/>)}
    {valid.map((p,i)=><g key={p.year}><circle cx={x(p.year)} cy={y(p[metric] as number)} r="4" fill="var(--heat-5)"/><title>{p.year}: {p[metric]} {unit}</title>{(valid.length<8||i%2===0||i===valid.length-1)&&<text x={x(p.year)} y={h-12} fill="var(--muted)" fontSize="11" textAnchor="middle">{p.year}</text>}</g>)}
    <text x="15" y={h/2} fill="var(--muted)" fontSize="11" textAnchor="middle" transform={`rotate(-90 15 ${h/2})`}>{unit}</text>
  </svg></div>
}
