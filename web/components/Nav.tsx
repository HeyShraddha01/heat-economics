"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import ResearchSources from "@/components/ResearchSources";

export default function Nav() {
  const path = usePathname();
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [query, setQuery] = useState("");
  useEffect(() => {
    const syncQuery = () => setQuery(window.location.search);
    syncQuery();
    window.addEventListener("popstate", syncQuery);
    window.addEventListener("state-query-change", syncQuery);
    return () => {
      window.removeEventListener("popstate", syncQuery);
      window.removeEventListener("state-query-change", syncQuery);
    };
  }, [path]);
  useEffect(() => {
    const saved = localStorage.getItem("heat-theme");
    const next = saved === "light" || saved === "dark" ? saved : (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    setTheme(next);
    document.documentElement.dataset.theme = next;
  }, []);
  const toggle = () => {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    document.documentElement.dataset.theme = next;
    localStorage.setItem("heat-theme", next);
  };
  const items = [{ href: "/", label: "Overview" }, { href: "/state", label: "State profile" }, { href: "/grid", label: "Heat & grid" }];
  return <header className="app-header"><div className="header-inner">
    <Link className="brand" href="/"><span className="brand-mark">H</span><span>Heat &amp; Women&apos;s Work<small>Research dashboard · India</small></span></Link>
    <nav className="tabs" aria-label="Primary navigation">{items.map((it) => <Link key={it.href} href={it.href + query} aria-current={path === it.href ? "page" : undefined} className={path === it.href ? "active" : ""}>{it.label}</Link>)}</nav>
    <div className="header-actions"><ResearchSources/><button className="theme-toggle" onClick={toggle} aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`} title="Toggle colour theme">{theme === "dark" ? "☼" : "◐"}<span>{theme === "dark" ? "Light" : "Dark"}</span></button></div>
  </div></header>;
}
