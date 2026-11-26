"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion } from "motion/react";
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
    const next =
      saved === "light" || saved === "dark"
        ? saved
        : matchMedia("(prefers-color-scheme: dark)").matches
          ? "dark"
          : "light";
    setTheme(next);
    document.documentElement.dataset.theme = next;
  }, []);

  const toggle = () => {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    document.documentElement.dataset.theme = next;
    localStorage.setItem("heat-theme", next);
  };

  const items = [
    { href: "/", label: "Story & Atlas" },
    { href: "/state", label: "State Profile" },
    { href: "/grid", label: "Heat & Grid" },
  ];

  return (
    <>
      <div className="reading-progress" aria-hidden="true" />
      <header className="app-header">
        <div className="header-inner">
          <Link className="brand" href="/">
            <span className="brand-mark" aria-hidden="true">
              <svg viewBox="0 0 24 24" width="18" height="18" fill="none">
                <circle cx="12" cy="11" r="4.5" fill="currentColor" />
                <path
                  d="M3 17.5h18M5.5 20.5h13"
                  stroke="currentColor"
                  strokeWidth="1.6"
                  strokeLinecap="round"
                />
              </svg>
            </span>
            <span>
              Where Heat Meets Women&apos;s Work
              <small>India Data Story &amp; Atlas</small>
            </span>
          </Link>
          <nav className="tabs" aria-label="Primary navigation">
            {items.map((it) => {
              const active = path === it.href;
              return (
                <Link
                  key={it.href}
                  href={it.href + query}
                  aria-current={active ? "page" : undefined}
                  className={active ? "active" : ""}
                >
                  {active && (
                    <motion.span
                      layoutId="nav-active-pill"
                      className="nav-active-pill"
                      aria-hidden="true"
                      transition={{ type: "spring", stiffness: 460, damping: 36 }}
                    />
                  )}
                  <span className="nav-tab-label">{it.label}</span>
                </Link>
              );
            })}
          </nav>
          <div className="header-actions">
            <ResearchSources />
            <button
              className="theme-toggle"
              onClick={toggle}
              aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
              title="Toggle colour theme"
            >
              {theme === "dark" ? "☼" : "◐"}
              <span>{theme === "dark" ? "Light" : "Dark"}</span>
            </button>
          </div>
        </div>
      </header>
    </>
  );
}
