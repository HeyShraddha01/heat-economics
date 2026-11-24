// Shared-selection URL helpers. The selected state lives in the `?state=` query so
// selections are shareable deep links (ui_design_directives.md §8, §12). Values are
// URL-encoded state names; switch to ISO codes once real codes replace the snapshot
// placeholders.

export function readStateParam(): string | null {
  if (typeof window === "undefined") return null;
  return new URLSearchParams(window.location.search).get("state");
}

export function writeStateParam(name: string): void {
  if (typeof window === "undefined") return;
  const url = new URL(window.location.href);
  url.searchParams.set("state", name);
  window.history.pushState({}, "", url.toString());
  notifyStateParamChange();
}

export function notifyStateParamChange(): void {
  if (typeof window !== "undefined") window.dispatchEvent(new Event("state-query-change"));
}

export function stateHref(name: string): string {
  return `/state?state=${encodeURIComponent(name)}`;
}
