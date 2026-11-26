"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { sources } from "@/lib/sources";
import { loadSnapshot, type ClaimRecord } from "@/lib/data";

export function SourceLink({ sourceId, label = "Source details" }: { sourceId: string; label?: string }) {
  return <button className="source-link" type="button" onClick={() => window.dispatchEvent(new CustomEvent("research-source-open", { detail: sourceId }))}>{label} ↗</button>;
}

export function InfoButton({ sourceId, label = "Read definitions, assumptions and sources" }: { sourceId: string; label?: string }) {
  return <button className="info-button" type="button" aria-label={label} title={label} onClick={() => window.dispatchEvent(new CustomEvent("research-source-open", { detail: sourceId }))}><span aria-hidden="true">i</span></button>;
}

function isExternalUrl(url: string): boolean {
  return url.startsWith("https://") || url.startsWith("http://");
}

export default function ResearchSources() {
  const dialog = useRef<HTMLDialogElement>(null);
  const [tab, setTab] = useState<"sources" | "claims">("sources");
  const [active, setActive] = useState(sources[0].id);
  const [claims, setClaims] = useState<ClaimRecord[] | null>(null);
  const [claimsLoading, setClaimsLoading] = useState(false);
  const [highlightedClaim, setHighlightedClaim] = useState<string | null>(null);
  const claimsRequested = useRef(false);

  const ensureClaimsLoaded = useCallback(() => {
    if (claimsRequested.current) return;
    claimsRequested.current = true;
    setClaimsLoading(true);
    loadSnapshot()
      .then((snap) => {
        setClaims(snap.claims ?? []);
      })
      .catch(() => {
        setClaims([]);
      })
      .finally(() => {
        setClaimsLoading(false);
      });
  }, []);

  useEffect(() => {
    const openSource = (event: Event) => {
      const id = (event as CustomEvent<string>).detail;
      setTab("sources");
      if (sources.some((s) => s.id === id)) setActive(id);
      ensureClaimsLoaded();
      if (!dialog.current?.open) dialog.current?.showModal();
    };
    const openClaims = (event: Event) => {
      const claimId = (event as CustomEvent<string>).detail;
      setTab("claims");
      setHighlightedClaim(claimId || null);
      ensureClaimsLoaded();
      if (!dialog.current?.open) dialog.current?.showModal();
    };
    window.addEventListener("research-source-open", openSource);
    window.addEventListener("research-claims-open", openClaims);
    return () => {
      window.removeEventListener("research-source-open", openSource);
      window.removeEventListener("research-claims-open", openClaims);
    };
  }, [ensureClaimsLoaded]);

  useEffect(() => {
    if (tab !== "claims" || !highlightedClaim || !claims?.length || !dialog.current) return;
    const escapedId =
      typeof CSS !== "undefined" && typeof CSS.escape === "function"
        ? CSS.escape(highlightedClaim)
        : highlightedClaim.replace(/"/g, '\\"');
    const row = dialog.current.querySelector(`[data-claim-id="${escapedId}"]`);
    if (row instanceof HTMLElement) {
      row.scrollIntoView({ block: "nearest", behavior: "smooth" });
    }
  }, [tab, highlightedClaim, claims]);

  const item = sources.find((s) => s.id === active) ?? sources[0];
  const activeClaims = useMemo(
    () => (claims ?? []).filter((c) => c.status !== "retired"),
    [claims]
  );
  const retiredClaims = useMemo(
    () => (claims ?? []).filter((c) => c.status === "retired"),
    [claims]
  );

  return (
    <>
      <button
        className="source-trigger"
        type="button"
        onClick={() => window.dispatchEvent(new CustomEvent("research-source-open", { detail: active }))}
      >
        Data provenance
      </button>
      <dialog
        className="source-dialog"
        ref={dialog}
        aria-labelledby="source-title"
        onClick={(e) => {
          if (e.target === dialog.current) dialog.current?.close();
        }}
      >
        <div className="source-dialog-head">
          <div>
            <div className="eyebrow">Research provenance</div>
            <h2 id="source-title">Data behind the findings</h2>
            <p>Trace each indicator to its publisher, local asset, processing, verification register and limits.</p>
            <div className="source-dialog-tabs" role="tablist" aria-label="Provenance views">
              <button
                type="button"
                role="tab"
                aria-selected={tab === "sources"}
                className={tab === "sources" ? "is-active" : ""}
                onClick={() => setTab("sources")}
              >
                Sources ({sources.length})
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={tab === "claims"}
                className={tab === "claims" ? "is-active" : ""}
                onClick={() => {
                  setTab("claims");
                  ensureClaimsLoaded();
                }}
              >
                Claims Register{claims != null ? ` (${activeClaims.length})` : ""}
              </button>
            </div>
          </div>
          <button
            className="source-close"
            type="button"
            aria-label="Close data provenance"
            onClick={() => dialog.current?.close()}
          >
            ×
          </button>
        </div>

        {tab === "sources" ? (
          <div className="source-layout" role="tabpanel" aria-label="Dataset sources">
            <nav className="source-list" aria-label="Datasets">
              {sources.map((s) => (
                <button
                  type="button"
                  key={s.id}
                  className={s.id === active ? "selected" : ""}
                  onClick={() => setActive(s.id)}
                >
                  {s.title}
                  <span>
                    {s.publisher}
                    <small className="source-list-status">{s.verification}</small>
                  </span>
                </button>
              ))}
            </nav>
            <article className="source-detail" key={item.id}>
              <div className="source-kicker">{item.publisher}</div>
              <div className="source-title-row">
                <h3>{item.title}</h3>
                <span className="verification-badge">{item.verification}</span>
              </div>
              <p className="verification-detail">{item.verificationDetail}</p>
              <div className="source-facts">
                <div><small>Period</small><span>{item.period}</span></div>
                <div><small>Geographic level</small><span>{item.geography}</span></div>
                <div><small>Variables</small><span>{item.variables}</span></div>
                <div><small>Transformation</small><span>{item.transformation}</span></div>
                <div><small>Limitations and uncertainty</small><span>{item.limitations}</span></div>
                <div><small>Local asset</small><code>{item.localAsset}</code></div>
                <div><small>Access / retrieval note</small><span>{item.retrieved}</span></div>
              </div>
              <div className="source-links">
                <strong>Explore source</strong>
                {item.links.map((link) => (
                  <a
                    key={link.href}
                    href={link.href}
                    target={link.href.startsWith("http") ? "_blank" : undefined}
                    rel={link.href.startsWith("http") ? "noreferrer" : undefined}
                  >
                    {link.label}
                    <span>↗</span>
                  </a>
                ))}
              </div>
            </article>
          </div>
        ) : (
          <div className="claims-panel" role="tabpanel" aria-label="Claims Register">
            {claimsLoading ? (
              <div className="note-box">Loading claims register from snapshot…</div>
            ) : activeClaims.length === 0 ? (
              <div className="note-box">No claim records are embedded in the current snapshot.</div>
            ) : (
              <>
                <div className="table-wrap">
                  <table className="claims-table">
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Status</th>
                        <th>Value</th>
                        <th>Claim &amp; usage</th>
                        <th>Verified</th>
                        <th>Source</th>
                      </tr>
                    </thead>
                    <tbody>
                      {activeClaims.map((c) => {
                        const statusClass =
                          c.status === "verified"
                            ? "is-verified"
                            : c.status === "retired"
                              ? "is-retired"
                              : "is-unverified";
                        return (
                          <tr
                            key={c.claim_id}
                            data-claim-id={c.claim_id}
                            className={highlightedClaim === c.claim_id ? "is-highlighted" : ""}
                          >
                            <td className="claim-id-cell">
                              <code>{c.claim_id}</code>
                            </td>
                            <td>
                              <span className={`claim-status-badge ${statusClass}`}>
                                {c.status}
                              </span>
                            </td>
                            <td className="claim-value-cell">{c.value || "—"}</td>
                            <td className="claim-text-cell">
                              <div>{c.text}</div>
                              {c.used_in && <small>Used in: {c.used_in}</small>}
                            </td>
                            <td className="claim-date-cell">{c.verified_on || "—"}</td>
                            <td className="claim-source-cell">
                              {c.source_url && isExternalUrl(c.source_url) ? (
                                <a href={c.source_url} target="_blank" rel="noreferrer">
                                  Primary ↗
                                </a>
                              ) : (
                                "—"
                              )}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>

                {retiredClaims.length > 0 && (
                  <details className="claims-retired">
                    <summary>Retired claims ({retiredClaims.length})</summary>
                    <div className="claims-retired-list">
                      {retiredClaims.map((c) => (
                        <div
                          key={c.claim_id}
                          data-claim-id={c.claim_id}
                          className={`claims-retired-item ${highlightedClaim === c.claim_id ? "is-highlighted" : ""}`}
                        >
                          <code>{c.claim_id}</code>
                          <span className="claim-status-badge is-retired">retired</span>
                          <span>{c.text}</span>
                          {c.value && <small>Recorded value: {c.value}</small>}
                        </div>
                      ))}
                    </div>
                  </details>
                )}
              </>
            )}
          </div>
        )}

        <footer className="source-dialog-foot">
          Status describes what was checked in this project; it does not imply that every input or proxy is independently validated. Missing or unverified evidence remains labelled.
        </footer>
      </dialog>
    </>
  );
}
