"use client";

import { useEffect, useRef, useState } from "react";
import { sources } from "@/lib/sources";

export function SourceLink({ sourceId, label = "Source details" }: { sourceId: string; label?: string }) {
  return <button className="source-link" type="button" onClick={() => window.dispatchEvent(new CustomEvent("research-source-open", { detail: sourceId }))}>{label} ↗</button>;
}

export function InfoButton({ sourceId, label = "Read definitions, assumptions and sources" }: { sourceId: string; label?: string }) {
  return <button className="info-button" type="button" aria-label={label} title={label} onClick={() => window.dispatchEvent(new CustomEvent("research-source-open", { detail: sourceId }))}><span aria-hidden="true">i</span></button>;
}

export default function ResearchSources() {
  const dialog = useRef<HTMLDialogElement>(null);
  const [active, setActive] = useState(sources[0].id);
  const item = sources.find(s => s.id === active) ?? sources[0];
  useEffect(() => {
    const open = (event: Event) => {
      const id = (event as CustomEvent<string>).detail;
      if (sources.some(s => s.id === id)) setActive(id);
      if (!dialog.current?.open) dialog.current?.showModal();
    };
    window.addEventListener("research-source-open", open);
    return () => window.removeEventListener("research-source-open", open);
  }, []);
  return <>
    <button className="source-trigger" type="button" onClick={() => window.dispatchEvent(new CustomEvent("research-source-open", { detail: active }))}>Data provenance</button>
    <dialog className="source-dialog" ref={dialog} aria-labelledby="source-title" onClick={e => { if (e.target === dialog.current) dialog.current?.close(); }}>
      <div className="source-dialog-head"><div><div className="eyebrow">Research provenance</div><h2 id="source-title">Data behind the findings</h2><p>Trace each indicator to its publisher, local asset, processing and limits.</p></div><button className="source-close" aria-label="Close data provenance" onClick={() => dialog.current?.close()}>×</button></div>
      <div className="source-layout">
        <nav className="source-list" aria-label="Datasets">{sources.map(s => <button type="button" key={s.id} className={s.id === active ? "selected" : ""} onClick={() => setActive(s.id)}>{s.title}<span>{s.publisher}<small className="source-list-status">{s.verification}</small></span></button>)}</nav>
        <article className="source-detail" key={item.id}>
          <div className="source-kicker">{item.publisher}</div><div className="source-title-row"><h3>{item.title}</h3><span className="verification-badge">{item.verification}</span></div><p className="verification-detail">{item.verificationDetail}</p>
          <div className="source-facts"><div><small>Period</small><span>{item.period}</span></div><div><small>Geographic level</small><span>{item.geography}</span></div><div><small>Variables</small><span>{item.variables}</span></div><div><small>Transformation</small><span>{item.transformation}</span></div><div><small>Limitations and uncertainty</small><span>{item.limitations}</span></div><div><small>Local asset</small><code>{item.localAsset}</code></div><div><small>Access / retrieval note</small><span>{item.retrieved}</span></div></div>
          <div className="source-links"><strong>Explore source</strong>{item.links.map(link => <a key={link.href} href={link.href} target={link.href.startsWith("http") ? "_blank" : undefined} rel={link.href.startsWith("http") ? "noreferrer" : undefined}>{link.label}<span>↗</span></a>)}</div>
        </article>
      </div>
      <footer className="source-dialog-foot">Status describes what was checked in this project; it does not imply that every input or proxy is independently validated. Missing or unverified evidence remains labelled.</footer>
    </dialog>
  </>;
}
