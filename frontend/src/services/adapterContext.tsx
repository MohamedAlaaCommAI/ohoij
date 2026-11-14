// ============================================================
// Adapter selection — single switch point for the app.
// Default: REAL MERIDIAN output. "Demonstration mode" (clearly
// labeled) available from the header; every data surface renders
// the adapter provenance banner.
// ============================================================

import { createContext, useContext, useMemo } from "react";
import type { ApiAdapter } from "./apiAdapter";
import { RealMeridianAdapter } from "./realAdapter";
import { MockAdapter } from "./mockAdapter";

export type AdapterMode = "real" | "mock";

interface Ctx {
  adapter: ApiAdapter;
  mode: AdapterMode;
}

const AdapterCtx = createContext<Ctx>({
  adapter: new RealMeridianAdapter(),
  mode: "real",
});

export function AdapterProvider({ mode, children }: { mode: AdapterMode; children: React.ReactNode }) {
  const ctx = useMemo<Ctx>(
    () => (mode === "mock" ? { adapter: new MockAdapter(), mode } : { adapter: new RealMeridianAdapter(), mode }),
    [mode]
  );
  return <AdapterCtx.Provider value={ctx}>{children}</AdapterCtx.Provider>;
}

export function useApi(): Ctx {
  return useContext(AdapterCtx);
}

/** Initial mode from the ?mode= query parameter (deep-link support). */
export function modeFromQuery(): AdapterMode {
  if (typeof window === "undefined") return "real";
  return new URLSearchParams(window.location.search).get("mode") === "mock" ? "mock" : "real";
}
