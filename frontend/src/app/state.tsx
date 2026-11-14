import { createContext, useContext } from "react";
import type { Site } from "../types";

// ---------- app state ----------
export type Page =
  | "landing" | "planets" | "explorer" | "profile" | "ranking"
  | "fidelity" | "portfolio" | "comparison" | "provenance" | "about";

interface NavCtx {
  page: Page;
  go: (p: Page) => void;
  planet: "moon" | "mars" | null;
  setPlanet: (b: "moon" | "mars" | null) => void;
  targetId: string | null;
  setTargetId: (id: string) => void;
  selectedAnalog: string | null;
  setSelectedAnalog: (id: string | null) => void;
  compareList: string[];
  toggleCompare: (id: string) => void;
  clearCompare: () => void;
}

export const NavContext = createContext<NavCtx>(null as unknown as NavCtx);
export const useNav = () => useContext(NavContext);

// ---------- helpers ----------
export const bodyLabel: Record<string, string> = { earth: "Earth", moon: "Moon", mars: "Mars" };

export function quadrantBadge(q: string): { label: string; cls: string } {
  switch (q) {
    case "strong_analog_favorable": return { label: "STRONG ANALOG · FAVORABLE", cls: "badge green" };
    case "strong_analog_hazardous": return { label: "STRONG ANALOG · HAZARDOUS", cls: "badge gold" };
    case "weak_analog_favorable": return { label: "WEAK ANALOG · FAVORABLE", cls: "badge blue" };
    default: return { label: "WEAK ANALOG · HAZARDOUS", cls: "badge red" };
  }
}

export function siteById(sites: Site[], id: string): Site | undefined {
  return sites.find((s) => s.id === id);
}

export function fmtCoord(lat: number, lon: number): string {
  const ns = lat >= 0 ? "N" : "S";
  const ew = lon >= 0 ? "E" : "W";
  return `${Math.abs(lat).toFixed(2)}° ${ns}, ${Math.abs(lon).toFixed(2)}° ${ew}`;
}

export function Missing({ label = "MISSING — not measured in shipped release" }: { label?: string }) {
  return <span className="badge missing">{label}</span>;
}
