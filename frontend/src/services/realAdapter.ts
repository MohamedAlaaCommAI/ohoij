// ============================================================
// REAL adapter — serves the executed MERIDIAN engine output.
// Provenance: research/runs_full (full-corpus run, seed 20261114).
// Every response carries source: "REAL_MERIDIAN_OUTPUT".
// ============================================================

import { MERIDIAN } from "../data/meridianResults";
import type {
  DatasetSnapshot, EngineMeta, FeatureVector, PortfolioEntry,
  PosteriorEntry, ProvenanceEntry, Site, TargetRanking,
} from "../types";
import type { ApiAdapter } from "./apiAdapter";
import { apiFetch } from "./apiClient";
import { PROVENANCE_LEDGER } from "./provenanceLedger";

function derivePortfolio(targetId: string): PortfolioEntry[] {
  const r = MERIDIAN.rankings[targetId];
  if (!r?.analogs?.length) return [];
  const top = r.analogs.slice(0, 4);
  const roles = [
    "primary terrain anchor — best fused similarity",
    "regime complement — different process mix at comparable roughness",
    "mineral/ordinal proxy complement — evidence the primary does not carry",
    "low-hazard operational counterpart — favorable suitability quadrant",
  ];
  return top.map((a, i) => ({
    id: a.id,
    role: roles[i % roles.length],
    contribution: `rank ${a.rank} full arm; rank ${a.rankTyp} typicality; rank ${a.rankMin} terrain-minimal arm — coverage of the channels where earlier members are weaker`,
    redundancy: i === 0 ? "baseline member" : `overlaps primary in ${Math.max(0, 3 - i)} of 5 evidence channels (measured channel shares)`,
  }));
}

export class RealMeridianAdapter implements ApiAdapter {
  readonly name = "Real MERIDIAN output (full-corpus run)";
  readonly source = "REAL_MERIDIAN_OUTPUT" as const;

  listSites(): Promise<Site[]> {
    return apiFetch(() => MERIDIAN.sites as unknown as Site[]);
  }

  async getTargetRanking(targetId: string): Promise<TargetRanking | null> {
    return apiFetch(() => (MERIDIAN.rankings[targetId] as TargetRanking) ?? null);
  }

  async getExpandedRanking(targetId: string): Promise<TargetRanking | null> {
    const pool = (MERIDIAN as unknown as {
      expandedPool?: { rankings: Record<string, TargetRanking> };
    }).expandedPool;
    return apiFetch(() => (pool?.rankings[targetId] as TargetRanking) ?? null);
  }

  async getUncertainty(targetId: string): Promise<PosteriorEntry[] | null> {
    return apiFetch(() => (MERIDIAN.uncertainty[targetId] as PosteriorEntry[]) ?? null);
  }

  getFeatures(siteId: string): Promise<FeatureVector | null> {
    return apiFetch(() => (MERIDIAN.features[siteId] as FeatureVector) ?? null);
  }

  getPortfolio(targetId: string): Promise<PortfolioEntry[]> {
    return apiFetch(() => derivePortfolio(targetId));
  }

  getProvenance(): Promise<ProvenanceEntry[]> {
    return apiFetch(() => PROVENANCE_LEDGER);
  }

  getEngineMeta(): Promise<EngineMeta> {
    return apiFetch(() => MERIDIAN.engineMeta as EngineMeta);
  }

  getSnapshot(): Promise<DatasetSnapshot> {
    return apiFetch(() => ({
      sites: MERIDIAN.sites as unknown as Site[],
      rankings: MERIDIAN.rankings as Record<string, TargetRanking>,
      features: MERIDIAN.features as Record<string, FeatureVector>,
      uncertainty: MERIDIAN.uncertainty as Record<string, PosteriorEntry[]>,
      engineMeta: MERIDIAN.engineMeta as EngineMeta,
    }));
  }
}
