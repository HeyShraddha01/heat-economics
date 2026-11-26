"use client";

import type { ClaimRecord } from "@/lib/data";

interface ClaimChipProps {
  claimId: string;
  claims?: ClaimRecord[];
  label?: string;
}

export default function ClaimChip({ claimId, claims, label }: ClaimChipProps) {
  const claim = claims?.find((c) => c.claim_id === claimId);
  const status = claim?.status ?? (claims ? "unverified" : null);
  const statusClass =
    status === "verified"
      ? "is-verified"
      : status
        ? "is-unverified"
        : "";

  const displayText = status
    ? `${label ?? claimId} · ${status}`
    : (label ?? claimId);

  const title = claim
    ? `${claim.claim_id} (${claim.status}): ${claim.text}`
    : `Inspect ${claimId} in the Claims Register`;

  return (
    <button
      type="button"
      className={`claim-chip ${statusClass}`.trim()}
      title={title}
      aria-label={`Inspect claim ${claimId}${status ? `, status ${status}` : ""}, in Claims Register`}
      onClick={() =>
        window.dispatchEvent(
          new CustomEvent("research-claims-open", { detail: claimId })
        )
      }
    >
      <span className="claim-chip-dot" aria-hidden="true" />
      <span>{displayText}</span>
    </button>
  );
}
