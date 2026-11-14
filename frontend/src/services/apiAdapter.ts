// ============================================================
// API ADAPTER ARCHITECTURE
//
// The UI depends only on this interface — never on a concrete
// dataset. Two implementations ship:
//   • realAdapter  — REAL MERIDIAN engine output (baked in, provenance
//                    "REAL_MERIDIAN_OUTPUT")
//   • mockAdapter  — clearly-labeled demonstration data (provenance
//                    "MOCK_DEMONSTRATION")
//
// When the scientific backend becomes available, implement
// HttpApiAdapter with the same interface:
//
//   GET /api/sites                       -> Site[]
//   GET /api/targets/{id}/rankings       -> TargetRanking
//   GET /api/targets/{id}/uncertainty    -> PosteriorEntry[]
//   GET /api/sites/{id}/features         -> FeatureVector
//   GET /api/targets/{id}/portfolio      -> PortfolioEntry[]
//   GET /api/provenance                  -> ProvenanceEntry[]
//   GET /api/meta                        -> EngineMeta
//
// ASSUMPTIONS (documented, not claimed as existing endpoints):
//   - JSON responses with the shapes in src/types.ts
//   - scores are pool-relative distances, never probabilities
//   - missing evidence arrives as null (never 0)
//   - the backend enforces the similarity/suitability separation
// ============================================================

import type {
  DatasetSnapshot, EngineMeta, FeatureVector, PortfolioEntry,
  PosteriorEntry, ProvenanceEntry, Site, TargetRanking,
} from "../types";

export interface ApiAdapter {
  readonly name: string;
  readonly source: "REAL_MERIDIAN_OUTPUT" | "MOCK_DEMONSTRATION";
  listSites(): Promise<Site[]>;
  getTargetRanking(targetId: string): Promise<TargetRanking | null>;
  /** Expanded-pool ranking (v1.1 expanded-pool integration, 529-site pool). Optional: adapters
   *  without the expanded run simply return null. */
  getExpandedRanking?(targetId: string): Promise<TargetRanking | null>;
  getUncertainty(targetId: string): Promise<PosteriorEntry[] | null>;
  getFeatures(siteId: string): Promise<FeatureVector | null>;
  getPortfolio(targetId: string): Promise<PortfolioEntry[]>;
  getProvenance(): Promise<ProvenanceEntry[]>;
  getEngineMeta(): Promise<EngineMeta>;
  /** snapshot accessor used by the CSV exporter */
  getSnapshot(): Promise<DatasetSnapshot>;
}
