"use client";

import { useEffect, useRef, useState } from "react";
import { GeoJSONSource, LngLatBounds, Map, Popup, setWorkerUrl } from "maplibre-gl";
import type { FilterSpecification } from "maplibre-gl";
import type { Feature, FeatureCollection, MultiPolygon, Polygon } from "geojson";
import type { PropertyValueSpecification } from "@maplibre/maplibre-gl-style-spec";
import "maplibre-gl/dist/maplibre-gl.css";
import { SourceLink } from "@/components/ResearchSources";
import { formatNormalized } from "@/lib/data";

const maplibregl = { GeoJSONSource, LngLatBounds, Map, Popup };
setWorkerUrl("/maplibre-gl-worker.mjs");

export interface MapDetail {
  lfpr?: number;
  reliability?: string;
  rank?: number;
  rank_lo_90?: number;
  rank_hi_90?: number;
  composite?: number;
}

interface HeatMapProps {
  values: Record<string, number | null>;
  details?: Record<string, MapDetail>;
  selectedState?: string;
  onSelect?: (name: string) => void;
  metricLabel?: string;
}

const stateKey = (name: string) => name.toLowerCase().normalize("NFKD").replace(/[^a-z0-9]/g, "");
type StateProperties = {
  state: string;
  state_key?: string;
  value?: number;
  snapshot_state?: string;
  [key: string]: unknown;
};
type StateGeometry = Polygon | MultiPolygon;
type StateFeature = Feature<StateGeometry, StateProperties>;
type StateCollection = FeatureCollection<StateGeometry, StateProperties>;

function withJoinedValues(collection: StateCollection, values: Record<string, number | null>): StateCollection {
  const byKey = new globalThis.Map(Object.entries(values).map(([name, value]) => [stateKey(name), { name, value }]));
  return { ...collection, features: collection.features.map(feature => {
    const key = stateKey(feature.properties.state);
    const joined = byKey.get(key);
    const properties: StateProperties = { ...feature.properties, state_key: key };
    if (joined?.value == null) delete properties.value;
    else properties.value = joined.value;
    if (joined?.name) properties.snapshot_state = joined.name;
    return { ...feature, properties };
  }) };
}

function getJoinCount(collection: StateCollection, values: Record<string, number | null>) {
  const byKey = new globalThis.Map(Object.entries(values).map(([name, value]) => [stateKey(name), { name, value }]));
  const mappedFeatures = collection.features.filter(feature => byKey.has(stateKey(feature.properties.state)));
  const mappedNames = new Set(mappedFeatures.map(feature => byKey.get(stateKey(feature.properties.state))?.name));
  const missing = collection.features.filter(feature => byKey.get(stateKey(feature.properties.state))?.value == null).map(feature => feature.properties.state);
  return { matched: collection.features.length - missing.length, total: collection.features.length, missing, unmapped: [...byKey.values()].filter(row => !mappedNames.has(row.name)).map(row => row.name) };
}

function fillColor(values: Record<string, number | null>, dark: boolean): PropertyValueSpecification<string> {
  const valid = Object.values(values).filter((value): value is number => value != null && Number.isFinite(value));
  const min = valid.length ? Math.min(...valid) : 0;
  const max = valid.length ? Math.max(...valid) : 1;
  const empty = dark ? "#495d76" : "#ddd6c7";
  if (min === max && valid.length) return ["case", ["has", "value"], "#e8a63e", empty] as PropertyValueSpecification<string>;
  const midpoint = min === max ? max : (min + max) / 2;
  const high = dark ? "#f07854" : "#c44228";
  return ["case", ["has", "value"], ["interpolate", ["linear"], ["get", "value"], min, "#58a89b", midpoint, "#e8a63e", max, high], empty] as PropertyValueSpecification<string>;
}

export default function HeatMap({ values, details={}, selectedState="", onSelect, metricLabel="Exposure index" }: HeatMapProps) {
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<Map | null>(null);
  const geoRef = useRef<StateCollection | null>(null);
  const [joinCount,setJoinCount]=useState<{matched:number;total:number;missing:string[];unmapped:string[]}|null>(null);
  const valuesRef = useRef(values); valuesRef.current = values;
  const detailsRef = useRef(details); detailsRef.current = details;
  const selectedRef = useRef(selectedState); selectedRef.current = selectedState;
  const metricRef = useRef(metricLabel); metricRef.current = metricLabel;
  const selectRef = useRef(onSelect); selectRef.current = onSelect;
  useEffect(() => {
    if (!container.current || mapRef.current) return;
    const dark = document.documentElement.dataset.theme === "dark";
    const map = new maplibregl.Map({ container: container.current, style: { version: 8, sources: {}, layers: [{ id: "background", type: "background", paint: { "background-color": dark ? "#111215" : "#f7f4ee" } }] }, center: [79, 22], zoom: 3.2, attributionControl: false, cooperativeGestures: true });
    mapRef.current = map;
    const resizeObserver = new ResizeObserver(() => map.resize());
    resizeObserver.observe(container.current);
    map.on("load", async () => {
      let response: Response;
      try { response = await fetch("/data/india_district_states.json"); } catch { return; }
      if (!response.ok) return;
      let sourceGeo: StateCollection;
      try { sourceGeo = await response.json() as StateCollection; } catch { return; }
      setJoinCount(getJoinCount(sourceGeo, valuesRef.current));
      const geo = withJoinedValues(sourceGeo, valuesRef.current);
      geoRef.current = sourceGeo;
      map.addSource("states", { type: "geojson", data: geo });
      map.addLayer({ id: "state-fill", type: "fill", source: "states", paint: { "fill-color": fillColor(valuesRef.current, dark), "fill-opacity": 0.98 } });
      // Keep state-level shading, but show district borders inside each state as in
      // the earlier overview map. District geometry is only a visual boundary layer.
      try {
        const districtResponse = await fetch("/data/india_districts.json");
        if (districtResponse.ok) {
          const districts = await districtResponse.json();
          map.addSource("district-boundaries", { type: "geojson", data: districts });
          map.addLayer({ id: "district-boundary-lines", type: "line", source: "district-boundaries", paint: { "line-color": dark ? "#354d66" : "#b8bdb1", "line-width": 0.45, "line-opacity": 0.78 } });
        }
      } catch {
        // Keep the state map usable if district outlines fail to load.
      }
      map.addLayer({ id: "state-line", type: "line", source: "states", paint: { "line-color": dark ? "#9aafbd" : "#667c86", "line-width": 1.05, "line-opacity": 0.88 } });
      const initialFilter: FilterSpecification = ["==", ["get", "state_key"], stateKey(selectedRef.current || "")];
      map.addLayer({ id: "state-selected-glow", type: "line", source: "states", filter: initialFilter, paint: { "line-color": dark ? "#e86a4a" : "#c24124", "line-width": 6, "line-opacity": 0.35, "line-blur": 2.2 } });
      map.addLayer({ id: "state-selected-line", type: "line", source: "states", filter: initialFilter, paint: { "line-color": dark ? "#f3efe7" : "#17191c", "line-width": 2.4, "line-opacity": 1 } });
      const bounds = new maplibregl.LngLatBounds();
      geo.features.forEach((feature: StateFeature) => { const visit = (coords: unknown): void => { if (Array.isArray(coords) && typeof coords[0] === "number" && typeof coords[1] === "number") bounds.extend([coords[0],coords[1]]); else if (Array.isArray(coords)) coords.forEach(visit); }; visit(feature.geometry?.coordinates); });
      map.resize();
      if (!bounds.isEmpty()) map.fitBounds(bounds, { padding: 30, duration: 0 });
      const popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 10 });
      map.on("mousemove", "state-fill", (e) => {
        map.getCanvas().style.cursor = "pointer";
        const p = e.features?.[0]?.properties;
        if (!p) return;
        const v = p.value;
        const d = detailsRef.current[p.snapshot_state || p.state] ?? {};
        const rankRow =
          d.rank != null
            ? `Provisional rank: #${d.rank}${
                d.rank_lo_90 != null && d.rank_hi_90 != null
                  ? ` (90% interval: ${d.rank_lo_90}–${d.rank_hi_90})`
                  : ""
              }`
            : null;
        const rows = [
          `<strong>${p.snapshot_state || p.state}</strong>`,
          `${metricRef.current}: ${v == null ? "unavailable" : formatNormalized(Number(v))}`,
          rankRow,
          d.lfpr != null ? `Women’s LFPR: ${(d.lfpr * 100).toFixed(1)}%` : null,
          d.reliability ? `PLFS estimate RSE flag: ${d.reliability}` : null,
        ].filter(Boolean);
        popup.setLngLat(e.lngLat).setHTML(rows.join("<br/>")).addTo(map);
      });
      map.on("mouseleave", "state-fill", () => { map.getCanvas().style.cursor = ""; popup.remove(); });
      map.on("click", "state-fill", (e) => { const properties=e.features?.[0]?.properties; const name = (properties?.snapshot_state||properties?.state) as string | undefined; if (name) selectRef.current?.(name); });
    });
    return () => { resizeObserver.disconnect(); map.remove(); mapRef.current = null; };
  }, []);
  useEffect(() => { const map = mapRef.current; if (!map?.getSource("states")||!geoRef.current) return; setJoinCount(getJoinCount(geoRef.current, values));const geo=withJoinedValues(geoRef.current, values); (map.getSource("states") as GeoJSONSource).setData(geo);map.setPaintProperty("state-fill","fill-color",fillColor(values,document.documentElement.dataset.theme==="dark")); }, [values]);
  useEffect(() => { const map = mapRef.current; if (!map?.getLayer("state-selected-line")) return; const filter: FilterSpecification = ["==", ["get", "state_key"], stateKey(selectedState || "")]; map.setFilter("state-selected-glow", filter); map.setFilter("state-selected-line", filter); }, [selectedState]);
  useEffect(()=>{const root=document.documentElement;const observer=new MutationObserver(()=>{const map=mapRef.current;if(!map?.getLayer("state-fill"))return;const dark=root.dataset.theme==="dark";map.setPaintProperty("background","background-color",dark?"#111215":"#f7f4ee");map.setPaintProperty("state-line","line-color",dark?"#9aafbd":"#667c86");if(map.getLayer("district-boundary-lines"))map.setPaintProperty("district-boundary-lines","line-color",dark?"#354d66":"#b8bdb1");if(map.getLayer("state-selected-glow"))map.setPaintProperty("state-selected-glow","line-color",dark?"#e86a4a":"#c24124");if(map.getLayer("state-selected-line"))map.setPaintProperty("state-selected-line","line-color",dark?"#f3efe7":"#17191c");map.setPaintProperty("state-fill","fill-color",fillColor(valuesRef.current,dark));});observer.observe(root,{attributes:true,attributeFilter:["data-theme"]});return()=>observer.disconnect()},[]);
  const scaleValues=Object.values(values).filter((value):value is number=>value!=null&&Number.isFinite(value));
  const scaleMin=scaleValues.length?Math.min(...scaleValues):null;const scaleMax=scaleValues.length?Math.max(...scaleValues):null;
  const indicatorSourceId = metricLabel.includes("Adaptive")
    ? "adaptive-capacity"
    : metricLabel.includes("Sensitivity")
      ? "labour-indicators"
      : "methodology";
  return <div className="map-block"><div className="map-frame"><div ref={container} className="map-canvas"/><div className="map-zoom"><button aria-label="Zoom in" onClick={()=>mapRef.current?.zoomIn()}>+</button><button aria-label="Zoom out" onClick={()=>mapRef.current?.zoomOut()}>−</button></div></div><div className="map-legend map-legend-inline"><strong>{metricLabel}</strong><div className="legend-gradient"/><div className="legend-labels"><span>{scaleMin==null?"—":`Lower · ${scaleMin.toFixed(2)}`}</span><span>{scaleMax==null?"—":`Higher · ${scaleMax.toFixed(2)}`}</span></div><small className="map-scale-note">Relative scale · higher values mean more of this measure.</small><div className="legend-missing"><i/> No matched estimate</div>{joinCount&&<details className="map-coverage"><summary>Value join · {joinCount.matched}/{joinCount.total} map features</summary><p>Map features without a value: {joinCount.missing.join(", ")||"none"}.</p><p>Snapshot states without map geometry: {joinCount.unmapped.join(", ")||"none"}.</p></details>}<SourceLink sourceId="district-boundaries" label="Boundary source & limits"/><SourceLink sourceId={indicatorSourceId} label="Indicator calculation & source"/></div></div>;
}
