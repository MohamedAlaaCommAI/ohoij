// ============================================================
// PROVENANCE LEDGER — the transparent source record rendered on
// the Data Provenance page. Values mirror the shipped
// Dataset_Manifest / resolution_metadata of the AnalogAtlas
// releases and the MERIDIAN run configuration.
// ============================================================

import type { ProvenanceEntry } from "../types";

export const PROVENANCE_LEDGER: ProvenanceEntry[] = [
  {
    layer: "Terrain (Earth)",
    source: "Copernicus GLO-30 DEM (ESA) via Planetary Computer STAC; shipped corpus re-acquisition",
    measurement: "relief, slope percentiles, physical-wavelength roughness (150/450/1500 m), TPI, TRI, variogram, PSD",
    units: "m, deg, bits, dimensionless",
    resolution: "≈30.9 m posting; 12 km windows; wavelengths ≥ 62 m supported",
    availability: "60/60 Earth sites",
    limitation: "no subsurface information; ordinals capped by sensor physics",
  },
  {
    layer: "Terrain (Moon)",
    source: "SLDEM2015 / LDEM-128 / LOLA AOI windows (NASA PDS); 463 m MOLA mosaic for Mars targets in cross-planet mode",
    measurement: "same core schema, aggregate-to-common-support discipline",
    units: "m, deg, bits, dimensionless",
    resolution: "≈237 m posting (128 ppd); bands < 474 m excluded pairwise (κ=2)",
    availability: "35/35 Moon sites",
    limitation: "Kaguya MI mineralogy stops at ±50° latitude; PSR-adjacent LOLA sparsity (valid fractions 0.04–0.52 flagged)",
  },
  {
    layer: "Terrain (Mars)",
    source: "MOLA MEGDR 463 m mosaic + 34 MRO CTX DTMs (≤5 m) where available (NASA PDS)",
    measurement: "same core schema; effective-resolution tracked per window",
    units: "m, deg, bits, dimensionless",
    resolution: "463 m posting; bands < 926 m excluded pairwise (κ=2)",
    availability: "40/40 Mars sites (CTX refined: M001–M005)",
    limitation: "comparison against 30.9 m Earth windows systematically loses fine-scale bands — reliability ρ dims the exchange instead of hiding it",
  },
  {
    layer: "Mineralogy / maficity",
    source: "Kaguya MI (Moon, FeO wt% + mineral percentages); Sentinel-2 indices (Earth); USGS geologic units (Mars ages, Fortezzo 2020 / Tanaka 2014)",
    measurement: "ordinal maficity ranks on percentile geometry — weight-capped channel",
    units: "wt%, ordinal ranks, Ma",
    resolution: "site-level tables",
    availability: "Moon 35/35; Earth 59/60; Mars ages 40/40",
    limitation: "cross-body mineral correspondence is ordinal, not compositional; never fused without the gate",
  },
  {
    layer: "Crater record",
    source: "Robbins Lunar (2018) & Mars (2012) crater databases",
    measurement: "craters ≥1 km in 1.5° window, log10 density — gated Moon↔Mars only (Earth record eroded)",
    units: "count, km, log10 density",
    resolution: "135/135 sites",
    availability: "complete",
    limitation: "scientifically undefined on Earth → excluded from numerator and denominator by the taxonomy",
  },
  {
    layer: "Suitability streams (context, never fused)",
    source: "Moon ice favorability (PSR/illumination summaries); Earth Landsat LST; DEM-derived hazard proxies (P90 slope, 1500 m roughness, relief)",
    measurement: "H index components: h_slope 0.4 / h_rough 0.3 / h_relief 0.2 / h_ice 0.1",
    units: "K, fraction, index [0,1]",
    resolution: "site-level",
    availability: "Moon ice 35/35; Earth thermal 60/60",
    limitation: "deliberately separated from similarity; thresholds are engineering heuristics with cited basis, not measurements",
  },
  {
    layer: "MERIDIAN engine",
    source: "This repository: meridian/ (Python), runners/run_experiments.py",
    measurement: "5 evidence channels, chance-calibrated fusion, jackknife + bootstrap uncertainty, 3-arm consensus",
    units: "D (chance units), S = 100·exp(−D), H [0,1]",
    resolution: "full 135-site corpus, 60-candidate pool, seed 20261114",
    availability: "17/17 contract tests; full-corpus run artifacts shipped",
    limitation: "S is a similarity score, NOT a probability; pool-relative semantics mean scores change if the pool changes",
  },
];
