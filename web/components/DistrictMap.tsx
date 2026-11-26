"use client";

import { useEffect, useRef, useState } from "react";
import { GeoJSONSource, LngLatBounds, Map, Popup, setWorkerUrl } from "maplibre-gl";
import type { Feature, FeatureCollection, Geometry } from "geojson";
import type { PropertyValueSpecification } from "@maplibre/maplibre-gl-style-spec";
import "maplibre-gl/dist/maplibre-gl.css";
import { SourceLink } from "@/components/ResearchSources";
import { formatNormalized } from "@/lib/data";

const maplibregl = { GeoJSONSource, LngLatBounds, Map, Popup };
setWorkerUrl("/maplibre-gl-worker.mjs");

type DistrictProperties = {
  district: string;
  state: string;
  state_key: string;
  district_key: string;
  display_only?: boolean;
  value?: number;
  [key: string]: unknown;
};
type DistrictFeature = Feature<Geometry, DistrictProperties>;
type DistrictCollection = FeatureCollection<Geometry, DistrictProperties>;
type StateOutlineProperties = { state: string; state_key: string; [key: string]: unknown };
type StateOutlineCollection = FeatureCollection<Geometry, StateOutlineProperties>;
const JAMMU_KASHMIR_KEY = "JAMMUANDKASHMIR";

function geometryCoordinates(geometry: Geometry): unknown[] {
  return geometry.type === "GeometryCollection"
    ? geometry.geometries.flatMap(geometryCoordinates)
    : geometry.coordinates;
}

function fillColor(values: Record<string, number | null>, dark: boolean): PropertyValueSpecification<string> {
  const valid = Object.values(values).filter((value): value is number => value != null && Number.isFinite(value));
  const min = valid.length ? Math.min(...valid) : 0;
  const max = valid.length ? Math.max(...valid) : 1;
  const low = "#58a89b";
  const mid = "#e8a63e";
  const high = dark ? "#f07854" : "#c44228";
  // Use one legible neutral for every geography without a matched estimate.
  // This keeps the merged Jammu & Kashmir region visibly light in dark mode.
  const empty = dark ? "#495d76" : "#ddd6c7";
  if (min === max && valid.length) return ["case", ["has", "value"], mid, empty] as PropertyValueSpecification<string>;
  const midpoint = (min + max) / 2;
  return ["case", ["has", "value"], ["interpolate", ["linear"], ["get", "value"], min, low, midpoint, mid, max, high], empty] as PropertyValueSpecification<string>;
}

function withValues(source: DistrictCollection, values: Record<string, number | null>): DistrictCollection {
  return {
    ...source,
    features: source.features.map((feature: DistrictFeature) => {
      const properties = { ...feature.properties };
      const value = values[properties.district_key];
      if (value == null || !Number.isFinite(value)) delete properties.value;
      else properties.value = value;
      return { ...feature, properties };
    }),
  };
}

export default function DistrictMap({
  values,
  metricLabel,
  formatValue,
  onSelectState,
}: {
  values: Record<string, number | null>;
  metricLabel: string;
  formatValue?: (value: number) => string;
  onSelectState?: (state: string) => void;
}) {
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<Map | null>(null);
  const boundariesRef = useRef<DistrictCollection | null>(null);
  const valuesRef = useRef(values);
  const labelRef = useRef(metricLabel);
  const formatterRef = useRef(formatValue);
  const selectRef = useRef(onSelectState);
  const [coverage, setCoverage] = useState<{ matched: number; total: number } | null>(null);
  valuesRef.current = values;
  labelRef.current = metricLabel;
  formatterRef.current = formatValue;
  selectRef.current = onSelectState;

  useEffect(() => {
    if (!container.current || mapRef.current) return;
    const dark = document.documentElement.dataset.theme === "dark";
    const map = new maplibregl.Map({
      container: container.current,
      style: { version: 8, sources: {}, layers: [{ id: "background", type: "background", paint: { "background-color": dark ? "#111215" : "#f7f4ee" } }] },
      center: [79, 22],
      zoom: 3.2,
      attributionControl: false,
      cooperativeGestures: true,
    });
    mapRef.current = map;
    const resizeObserver = new ResizeObserver(() => map.resize());
    resizeObserver.observe(container.current);

    map.on("load", async () => {
      try {
        const [districtResponse, stateResponse] = await Promise.all([
          fetch("/data/india_districts.json"),
          fetch("/data/india_district_states.json"),
        ]);
        if (!districtResponse.ok || !stateResponse.ok) return;
        const source = await districtResponse.json() as DistrictCollection;
        const stateOutlines = await stateResponse.json() as StateOutlineCollection;
        const jammuKashmirOutline = stateOutlines.features.find(feature => feature.properties.state_key === JAMMU_KASHMIR_KEY);
        if (!jammuKashmirOutline) throw new Error("Jammu & Kashmir outer boundary is missing");
        const districtFeatures = source.features.filter(feature => feature.properties.state_key !== JAMMU_KASHMIR_KEY);
        const jammuKashmirFeature: DistrictFeature = {
          type: "Feature",
          properties: {
            district: "Jammu & Kashmir",
            state: "Jammu & Kashmir",
            state_key: JAMMU_KASHMIR_KEY,
            district_key: `${JAMMU_KASHMIR_KEY}:aggregate`,
          },
          geometry: jammuKashmirOutline.geometry,
        };
        const displaySource: DistrictCollection = { ...source, features: [...districtFeatures, jammuKashmirFeature] };
        boundariesRef.current = displaySource;
        const joined = withValues(displaySource, valuesRef.current);
        setCoverage({ matched: joined.features.filter(feature => feature.properties.state_key !== JAMMU_KASHMIR_KEY && !feature.properties.display_only && feature.properties.value != null).length, total: districtFeatures.filter(feature => !feature.properties.display_only).length });
        map.addSource("districts", { type: "geojson", data: joined });
        map.addSource("district-state-outlines", { type: "geojson", data: stateOutlines });
        map.addLayer({ id: "district-fill", type: "fill", source: "districts", paint: { "fill-color": fillColor(valuesRef.current, dark), "fill-opacity": 0.96 } });
        map.addLayer({ id: "district-lines", type: "line", source: "districts", filter: ["all", ["!=", ["get", "state_key"], JAMMU_KASHMIR_KEY], ["!=", ["get", "display_only"], true]], paint: { "line-color": dark ? "#354d66" : "#b8bdb1", "line-width": 0.45, "line-opacity": 0.78 } });
        map.addLayer({ id: "district-state-lines", type: "line", source: "district-state-outlines", paint: { "line-color": dark ? "#9aafbd" : "#667c86", "line-width": 1.05, "line-opacity": 0.88 } });
        const bounds = new maplibregl.LngLatBounds();
        joined.features.forEach(feature => {
          const visit = (coords: unknown): void => {
            if (Array.isArray(coords) && typeof coords[0] === "number" && typeof coords[1] === "number") bounds.extend([coords[0], coords[1]]);
            else if (Array.isArray(coords)) coords.forEach(visit);
          };
          if (feature.geometry) visit(geometryCoordinates(feature.geometry));
        });
        map.resize();
        if (!bounds.isEmpty()) map.fitBounds(bounds, { padding: 30, duration: 0 });
        const popup = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 10 });
        map.on("mousemove", "district-fill", event => {
          map.getCanvas().style.cursor = "pointer";
          const properties = event.features?.[0]?.properties;
          if (!properties) return;
          if (properties.display_only) { map.getCanvas().style.cursor = ""; popup.remove(); return; }
          const value = properties.value == null ? "No estimate" : formatterRef.current?.(Number(properties.value)) ?? formatNormalized(Number(properties.value));
          const content = document.createElement("div");
          content.textContent = `${properties.district}, ${properties.state}\n${labelRef.current}: ${value}`;
          popup.setLngLat(event.lngLat).setDOMContent(content).addTo(map);
        });
        map.on("mouseleave", "district-fill", () => { map.getCanvas().style.cursor = ""; popup.remove(); });
        map.on("click", "district-fill", event => {
          const properties = event.features?.[0]?.properties;
          if (typeof properties?.state === "string" && !properties.display_only) selectRef.current?.(properties.state);
        });
      } catch {
        return;
      }
    });
    return () => { resizeObserver.disconnect(); map.remove(); mapRef.current = null; boundariesRef.current = null; };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const source = map?.getSource("districts") as GeoJSONSource | undefined;
    if (!source || !boundariesRef.current) return;
    const joined = withValues(boundariesRef.current, values);
    source.setData(joined);
    const districts = joined.features.filter(feature => feature.properties.state_key !== JAMMU_KASHMIR_KEY && !feature.properties.display_only);
    setCoverage({ matched: districts.filter(feature => feature.properties.value != null).length, total: districts.length });
    map?.setPaintProperty("district-fill", "fill-color", fillColor(values, document.documentElement.dataset.theme === "dark"));
  }, [values]);

  useEffect(() => {
    const root = document.documentElement;
    const observer = new MutationObserver(() => {
      const map = mapRef.current;
      if (!map?.getLayer("district-fill")) return;
      const dark = root.dataset.theme === "dark";
      map.setPaintProperty("background", "background-color", dark ? "#10253f" : "#f8f4e9");
      map.setPaintProperty("district-lines", "line-color", dark ? "#354d66" : "#b8bdb1");
      map.setPaintProperty("district-state-lines", "line-color", dark ? "#9aafbd" : "#667c86");
      map.setPaintProperty("district-fill", "fill-color", fillColor(valuesRef.current, dark));
    });
    observer.observe(root, { attributes: true, attributeFilter: ["data-theme"] });
    return () => observer.disconnect();
  }, []);

  const scaleValues = Object.values(values).filter((value): value is number => value != null && Number.isFinite(value));
  const min = scaleValues.length ? Math.min(...scaleValues) : null;
  const max = scaleValues.length ? Math.max(...scaleValues) : null;
  return <div className="map-block">
    <div className="map-frame"><div ref={container} className="map-canvas"/><div className="map-zoom"><button aria-label="Zoom in" onClick={() => mapRef.current?.zoomIn()}>+</button><button aria-label="Zoom out" onClick={() => mapRef.current?.zoomOut()}>−</button></div></div>
    <div className="map-legend map-legend-inline"><strong>{metricLabel}</strong><div className="legend-gradient"/><div className="legend-labels"><span>{min == null ? "—" : `Lower · ${formatValue?.(min) ?? min.toFixed(2)}`}</span><span>{max == null ? "—" : `Higher · ${formatValue?.(max) ?? max.toFixed(2)}`}</span></div><small className="map-scale-note">Relative scale · higher values mean more of this measure.</small><div className="legend-missing"><i/> No matched estimate</div><small>{coverage ? `${coverage.matched} of ${coverage.total} districts with estimates · Jammu & Kashmir shown as one grey region` : "District boundaries · 2021"}</small><SourceLink sourceId="district-boundaries" label="District boundary source & limits"/><SourceLink sourceId="methodology" label="Indicator calculation & source"/></div>
  </div>;
}
