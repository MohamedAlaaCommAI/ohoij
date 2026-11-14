import type { ReactNode } from "react";
import { useApi } from "../services/adapterContext";
import { useNav } from "../app/state";
import type { Page } from "../app/state";

/** Provenance banner — rendered on every data surface per the mock-data policy. */
export function SourceBanner() {
  const { adapter } = useApi();
  const real = adapter.source === "REAL_MERIDIAN_OUTPUT";
  return (
    <div className="row" style={{ marginBottom: 14 }}>
      <span className={`badge ${real ? "green" : "gold"}`}>
        {real ? "REAL MERIDIAN ENGINE OUTPUT" : "MOCK — DEMONSTRATION DATA ONLY"}
      </span>
      <span className="mono-chip">{adapter.name}</span>
    </div>
  );
}

export function Nav() {
  const { page, go, planet } = useNav();
  const { mode } = useApi();
  const items: Array<[Page, string]> = [
    ["landing", "Home"],
    ["planets", "Planets"],
    ["explorer", "Target Explorer"],
    ["ranking", "Analog Ranking"],
    ["fidelity", "Fidelity Profiles"],
    ["portfolio", "Portfolio"],
    ["comparison", "Comparison"],
    ["provenance", "Data Provenance"],
    ["about", "Method & Engine"],
  ];
  return (
    <nav className="nav">
      <div className="container nav-inner">
        <a className="brand" href="#" onClick={(e) => { e.preventDefault(); go("landing"); }}>
          <span className="dot" /> ANALOG<span style={{ color: "var(--gold)" }}>ATLAS</span>
        </a>
        <div className="nav-links">
          {items.map(([p, label]) => (
            <button key={p} className={page === p ? "active" : ""}
              onClick={() => { if (p !== "planets" || true) go(p); }}>
              {label}
            </button>
          ))}
          <button
            title="Toggle demonstration data mode"
            className={mode === "mock" ? "active" : ""}
            onClick={() => {
              const url = new URL(window.location.href);
              url.searchParams.set("mode", mode === "real" ? "mock" : "real");
              window.location.href = url.toString();
            }}
          >
            {mode === "real" ? "Demo data: off" : "Demo data: ON"}
          </button>
        </div>
        {planet && <span className="badge blue">{planet.toUpperCase()} TRACK</span>}
      </div>
    </nav>
  );
}

export function Footer() {
  return (
    <footer className="footer">
      <div className="container">
        <div className="row spread">
          <div>
            AnalogAtlas — planetary analog discovery · NASA Space Apps Challenge 2026<br />
            Challenge: “Identify Earth Locations that Analog the Permanent Moon Base Locations and Mars”
          </div>
          <div className="mono-chip">
            MERIDIAN v1.0.0 · 5 evidence channels · seed 20261114<br />
            S = 100·exp(−D) is a similarity score, never a probability
          </div>
        </div>
      </div>
    </footer>
  );
}

export function Stat({ v, k }: { v: ReactNode; k: string }) {
  return (
    <div className="card stat">
      <div className="v">{v}</div>
      <div className="k">{k}</div>
    </div>
  );
}

export function Loading({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="card" style={{ textAlign: "center", padding: 40 }}>
      <div className="muted">{label}</div>
    </div>
  );
}

export function ErrorBox({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="card" style={{ borderColor: "rgba(224,122,106,0.4)" }}>
      <h3 style={{ color: "var(--red)" }}>Data unavailable</h3>
      <p className="muted">{message}</p>
      {onRetry && <button className="btn ghost" onClick={onRetry}>Retry</button>}
    </div>
  );
}

export function EmptyState({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="card" style={{ textAlign: "center", padding: 40, borderStyle: "dashed" }}>
      <h3>{title}</h3>
      {hint && <p className="muted small">{hint}</p>}
    </div>
  );
}

export function ScoreBar({ value, max = 100 }: { value: number | null; max?: number }) {
  if (value === null || Number.isNaN(value)) return <span className="badge missing">MISSING</span>;
  const pct = Math.max(0, Math.min(100, (value / max) * 100));
  return (
    <div className="scorebar" style={{ minWidth: 90 }} title={String(value)}>
      <span style={{ width: `${pct}%` }} />
    </div>
  );
}

export function SectionTitle({ eyebrow, title, children }: { eyebrow: string; title: string; children?: ReactNode }) {
  return (
    <div className="section">
      <div className="eyebrow">{eyebrow}</div>
      <div className="row spread" style={{ alignItems: "baseline" }}>
        <h2>{title}</h2>
        {children}
      </div>
    </div>
  );
}
