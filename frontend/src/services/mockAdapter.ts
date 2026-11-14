// ============================================================
// MOCK adapter — DEMONSTRATION DATA ONLY.
// Per the provenance-labeling policy: clearly labeled,
// deliberately non-scientific values (flat ranges, obviously
// synthetic ids). NEVER presented as real results.
// ============================================================

import type {
  DatasetSnapshot, EngineMeta, FeatureVector, PortfolioEntry,
  PosteriorEntry, ProvenanceEntry, Site, TargetRanking,
} from "../types";
import type { ApiAdapter } from "./apiAdapter";
import { apiFetch } from "./apiClient";

const MOCK_SITES: Site[] = [
  { id: "DEMO-M-001", name: "Demo Crater (mock)", body: "mars", lat: 18.4, lon: 77.6,
    geology: "MOCK — demonstration geology unit", geomorphology: "MOCK — cratered plateau",
    posting_m: 463, validFrac: 1.0, quality: "MOCK" },
  { id: "DEMO-L-001", name: "Demo Polar Plateau (mock)", body: "moon", lat: -85.3, lon: 12.9,
    geology: "MOCK — demonstration geology unit", geomorphology: "MOCK — highland plateau",
    posting_m: 237, validFrac: 0.87, quality: "MOCK" },
  { id: "DEMO-E-001", name: "Demo Badlands (mock)", body: "earth", lat: 26.2, lon: 103.1,
    geology: "MOCK — demonstration geology unit", geomorphology: "MOCK — gully/badlands",
    posting_m: 30.93, validFrac: 1.0, quality: "MOCK" },
  { id: "DEMO-E-002", name: "Demo Desert (mock)", body: "earth", lat: -24.1, lon: -69.1,
    geology: "MOCK — demonstration geology unit", geomorphology: "MOCK — hyper-arid desert",
    posting_m: 30.93, validFrac: 1.0, quality: "MOCK" },
];

const MOCK_FEATURES: Record<string, FeatureVector> = Object.fromEntries(
  MOCK_SITES.map((s) => [s.id, {
    labels: ["Relief", "Slope", "Roughness", "Texture", "Thermal", "Mineralogy"],
    norm: [40 + (s.id.length % 4) * 12, 55, 35, 60, 45, 50],
    raw: [null, null, null, null, null, null], // mock: no physical values
    body: s.body,
  }])
);

const MOCK_RANKINGS: Record<string, TargetRanking> = Object.fromEntries(
  MOCK_SITES.filter((s) => s.body !== "earth").map((t, ti) => [t.id, {
    armTau: null,
    top1Arms: null,
    analogs: MOCK_SITES.filter((s) => s.body === "earth").map((s, i) => ({
      rank: i + 1, id: s.id,
      D: 0.5 + 0.1 * ((i + ti) % 5),          // synthetic, clearly non-scientific
      S: 60 - i * 4,
      H: 0.4 + 0.1 * ((i + ti) % 4),
      quadrant: i < 2 ? "strong_analog_favorable" : "weak_analog_favorable",
      rankTyp: i + 1, rankMin: ((i + 2) % 4) + 1, consensus: 1 + i,
    })),
  }])
);

const MOCK_PORTFOLIO: PortfolioEntry[] = MOCK_SITES.filter((s) => s.body === "earth")
  .slice(0, 3).map((s, i) => ({
    id: s.id, role: `MOCK role ${i + 1}`,
    contribution: "MOCK — demonstration contribution text",
    redundancy: "MOCK — demonstration redundancy text",
  }));

const MOCK_PROVENANCE: ProvenanceEntry[] = MOCK_SITES.map((s) => ({
  layer: `MOCK layer (${s.id})`,
  source: "MOCK — demonstration source",
  measurement: "MOCK", units: "MOCK", resolution: "MOCK",
  availability: "MOCK", limitation: "This is demonstration data only.",
}));

export class MockAdapter implements ApiAdapter {
  readonly name = "Mock demonstration data";
  readonly source = "MOCK_DEMONSTRATION" as const;

  listSites(): Promise<Site[]> { return apiFetch(() => MOCK_SITES); }
  getTargetRanking(id: string): Promise<TargetRanking | null> { return apiFetch(() => MOCK_RANKINGS[id] ?? null); }
  getUncertainty(_id: string): Promise<PosteriorEntry[] | null> { return apiFetch(() => null); }
  getFeatures(id: string): Promise<FeatureVector | null> { return apiFetch(() => MOCK_FEATURES[id] ?? null); }
  getPortfolio(_id: string): Promise<PortfolioEntry[]> { return apiFetch(() => MOCK_PORTFOLIO); }
  getProvenance(): Promise<ProvenanceEntry[]> { return apiFetch(() => MOCK_PROVENANCE); }
  getEngineMeta(): Promise<EngineMeta> {
    return apiFetch(() => ({
      summary: { note: "MOCK — demonstration metadata only" } as unknown as Record<string, number | string>,
      chanceLine: 36.7944, channels: ["MOCK"], arms: ["MOCK"], poolSize: MOCK_SITES.length,
    }));
  }
  getSnapshot(): Promise<DatasetSnapshot> {
    return apiFetch(() => ({
      sites: MOCK_SITES, rankings: MOCK_RANKINGS, features: MOCK_FEATURES,
      uncertainty: {}, engineMeta: { summary: {}, chanceLine: 36.7944, channels: [], arms: [], poolSize: MOCK_SITES.length },
    }));
  }
}
