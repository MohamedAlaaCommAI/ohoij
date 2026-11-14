// ============================================================
// AnalogAtlas domain types — shared by every adapter & page.
// The frontend NEVER hardcodes scientific values; all data
// arrives through an ApiAdapter implementation.
// ============================================================

export type Body = "earth" | "moon" | "mars";

export interface Site {
  id: string;            // "E001" | "L018" | "M001"
  name: string;
  body: Body;
  lat: number;
  lon: number;
  geology: string | null;
  geomorphology: string | null;
  posting_m: number;     // DEM grid posting (meters)
  validFrac: number | null;
  quality: string;
}

export interface AnalogEntry {
  rank: number;
  id: string;
  /** fused MERIDIAN distance, chance-calibrated: D=1 means "as different as a random Earth pair" */
  D: number | null;
  /** S = 100·exp(−D); the chance line is 100/e ≈ 36.8. NOT a probability. */
  S: number | null;
  /** operational suitability index H ∈ [0,1] — never fused into S */
  H: number | null;
  quadrant: string;
  rankTyp: number;       // typicality arm rank
  rankMin: number;       // terrain-minimal (lineage) arm rank
  consensus: number | null; // Agreement Navigator weighted Borda score
}

export interface TargetRanking {
  armTau: Record<string, number> | null;
  top1Arms: Record<string, string> | null;
  analogs: AnalogEntry[];
}

export interface PosteriorEntry {
  id: string;
  pointRank: number;
  meanRank: number;
  pRank1: number;
  ci90: [number, number];
}

export interface FeatureVector {
  labels: string[];
  /** 0–100 normalized for radar readability */
  norm: number[];
  /** physical values; null = unavailable (rendered as MISSING, never as 0) */
  raw: (number | null)[];
  body: Body;
}

export interface EngineMeta {
  summary: Record<string, number | string>;
  chanceLine: number;
  channels: string[];
  arms: string[];
  poolSize: number;
}

export interface ProvenanceEntry {
  layer: string;
  source: string;
  measurement: string;
  units: string;
  resolution: string;
  availability: string;
  limitation: string;
}

export interface PortfolioEntry {
  id: string;
  role: string;           // e.g. "primary terrain anchor"
  contribution: string;   // which evidence domains it covers
  redundancy: string;     // shared coverage with other members
}

export interface DatasetSnapshot {
  sites: Site[];
  rankings: Record<string, TargetRanking>;
  features: Record<string, FeatureVector>;
  uncertainty: Record<string, PosteriorEntry[]>;
  engineMeta: EngineMeta;
}

export interface ApiResponse<T> {
  ok: boolean;
  data?: T;
  error?: string;
  /** adapter provenance marker — every UI surface must render this */
  source: "REAL_MERIDIAN_OUTPUT" | "MOCK_DEMONSTRATION";
}
