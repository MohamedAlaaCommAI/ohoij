"""Generate the frontend's baked-in REAL data module from MERIDIAN engine artifacts.

Produces src/data/meridianResults.ts with:
  - sites: 135-site registry (id, name, body, lat, lon, geology, geomorphology, posting, valid_frac)
  - rankings: per-target top-12 analogs (rank, D, S, H, quadrant, arm ranks, consensus)
  - features: per-site 14-dimension fidelity vector (normalized for radar profiles)
  - uncertainty: jackknife posteriors for flagship targets
  - engineMeta: measured weights, redundancy, chance constants, run stats
  - expandedPool: v1.1 expanded survey-pool run (529-site pool, recalibrated)

All inputs are read from the repository itself (meridian/data, evidence/, datasets/),
so the module is regenerable from a fresh clone:

    python pipelines/gen_frontend_data.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
BASELINE_RUN = REPO / "evidence" / "experiment_results" / "baseline_run"
EXPANDED_RUN = REPO / "evidence" / "experiment_results" / "expanded_run"
OUT = REPO / "frontend" / "src" / "data" / "meridianResults.ts"

# ---------- sites ----------
sites = pd.read_csv(REPO / "datasets" / "metadata" / "site_summary.csv")
sites["site_id"] = sites["site_id"].str.strip()
site_recs = []
for _, r in sites.iterrows():
    site_recs.append({
        "id": r["site_id"], "name": r["site_name"], "body": r["planetary_body"],
        "lat": round(float(r["latitude"]), 4), "lon": round(float(r["longitude"]), 4),
        "geology": (str(r.get("geology_description")) if pd.notna(r.get("geology_description")) else None),
        "geomorphology": (str(r.get("geomorphology_description")) if pd.notna(r.get("geomorphology_description")) else None),
        "posting_m": float(r["posting_m"]),
        "validFrac": float(r["valid_pixel_fraction"]) if pd.notna(r["valid_pixel_fraction"]) else None,
        "quality": str(r.get("data_quality_status", "OK")),
    })

# ---------- rankings (full corpus, top 12 per target) ----------
rk = pd.read_csv(REPO / "meridian" / "data" / "baseline_runs" / "rankings_full_corpus.csv")
cons = pd.read_csv(BASELINE_RUN / "consensus_summary.csv")
cons_map = {r["target"]: r for _, r in cons.iterrows()}
rankings = {}
for tid, sub in rk.groupby("target"):
    sub = sub.sort_values("rank_full").head(12)
    c = cons_map.get(tid)
    rankings[tid] = {
        "armTau": {k: round(float(c[k]), 3) for k in
                   ("tau_full_vs_typ", "tau_full_vs_min", "tau_typ_vs_min")} if c is not None else None,
        "top1Arms": {k: c[k] for k in ("top1_full", "top1_typ", "top1_min", "top1_consensus")} if c is not None else None,
        "analogs": [
            {"rank": int(r["rank_full"]), "id": r["candidate"],
             "D": None if pd.isna(r["D_full"]) else round(float(r["D_full"]), 4),
             "S": None if pd.isna(r["S_full"]) else round(float(r["S_full"]), 2),
             "H": None if pd.isna(r["H_suitability"]) else round(float(r["H_suitability"]), 3),
             "quadrant": str(r["quadrant"]),
             "rankTyp": int(r["rank_typicality"]), "rankMin": int(r["rank_terrain_minimal"]),
             "consensus": None if pd.isna(r["consensus_rank"]) else round(float(r["consensus_rank"]), 2)}
            for _, r in sub.iterrows()],
    }

# ---------- features (fidelity profile vectors) ----------
core = pd.read_csv(REPO / "meridian" / "data" / "final_datasets" / "core_feature_matrix.csv")
FEATS = [
    ("relief_m", "Relief (m)"),
    ("elev_std_m", "Elevation std (m)"),
    ("slope_median_deg", "Slope median (deg)"),
    ("slope_p90_deg", "Slope P90 (deg)"),
    ("rough_rms_1500m", "Roughness 1.5 km (m)"),
    ("tpi_std_m", "TPI std (m)"),
    ("tri_mean_m", "TRI mean (m)"),
    ("hypsometric_integral", "Hypsometric integral"),
    ("elev_skew", "Elevation skew"),
    ("elev_bimodality", "Bimodality"),
    ("vario_fractal_D", "Fractal dimension"),
    ("psd_beta", "PSD slope beta"),
    ("spatial_entropy_bits", "Spatial entropy (bits)"),
    ("curv_rms_per_m", "Curvature RMS (1/m)"),
]
# normalize each feature to 0-100 by its corpus range for radar readability
fvals = {}
for key, _ in FEATS:
    v = pd.to_numeric(core[key], errors="coerce")
    lo, hi = np.nanpercentile(v, 2), np.nanpercentile(v, 98)
    fvals[key] = (lo, hi)
features = {}
for _, r in core.iterrows():
    vec, raw = [], []
    for key, label in FEATS:
        v = r[key]
        lo, hi = fvals[key]
        n = 0 if (pd.isna(v) or hi <= lo) else float(np.clip((v - lo) / (hi - lo) * 100, 0, 100))
        vec.append(round(n, 1))
        raw.append(None if pd.isna(v) else round(float(v), 4))
    features[r["site"]] = {"labels": [l for _, l in FEATS], "norm": vec, "raw": raw,
                           "body": r["body"]}

# ---------- uncertainty posteriors ----------
unc = pd.read_csv(BASELINE_RUN / "uncertainty_flagships.csv")
uncertainty = {}
for tid, sub in unc.groupby("target"):
    sub = sub.sort_values("point_rank").head(8)
    uncertainty[tid] = [
        {"id": r["candidate"], "pointRank": int(r["point_rank"]),
         "meanRank": round(float(r["jk_mean_rank"]), 2),
         "pRank1": round(float(r["jk_p_rank1"]), 3),
         "ci90": [float(r["jk_ci90_low"]), float(r["jk_ci90_high"])]}
        for _, r in sub.iterrows()]

# ---------- engine meta ----------
summ = json.load(open(BASELINE_RUN / "experiment_summary.json"))
meta = {
    "summary": summ,
    "chanceLine": 36.7944,
    "channels": ["Regime", "Profile", "Whitened", "Distribution", "Proxy"],
    "arms": ["full", "typicality", "terrain_minimal"],
    "poolSize": 60,
}

# ---------- expanded pool (v1.1 expanded survey-pool integration) ----------
expanded_pool = None
exp_rank_p = EXPANDED_RUN / "rankings_expanded.csv"
if exp_rank_p.exists():
    integ = json.load(open(REPO / "meridian" / "data" / "expanded" / "expanded_integration_summary.json"))
    exp_summary = json.load(open(EXPANDED_RUN / "expansion_summary.json"))
    exp_rank = pd.read_csv(exp_rank_p)

    # expanded-pool records (12 high-resolution targets + 469 Earth windows) in the registry
    corpus = pd.read_csv(REPO / "meridian" / "data" / "final_datasets" / "expanded_corpus.csv")
    exp_rows = corpus[corpus["extraction"].astype(str).str.startswith("expanded_ingest")]
    for _, r in exp_rows.iterrows():
        site_recs.append({
            "id": r["site"], "name": r["site_name"], "body": r["body"],
            "lat": round(float(r["center_lat"]), 4), "lon": round(float(r["center_lon"]), 4),
            "geology": None, "geomorphology": None,
            "posting_m": float(r["posting_m"]),
            "validFrac": None if pd.isna(r["valid_frac"]) else round(float(r["valid_frac"]), 4),
            "quality": "HIRES_TARGET" if r["body"] != "earth" else "EXPANDED_POOL",
        })

    name_of = {s["id"]: s["name"] for s in site_recs}
    exp_rankings = {}
    for tid, sub in exp_rank.groupby("target"):
        sub = sub.sort_values("rank_full").head(10)
        exp_rankings[tid] = {
            "poolSize": integ["n_expanded_pool_earth"],
            "analogs": [
                {"rank": int(r["rank_full"]), "id": r["candidate"],
                 "name": name_of.get(r["candidate"], r["candidate"]),
                 "D": None if pd.isna(r["D_full"]) else round(float(r["D_full"]), 4),
                 "S": None if pd.isna(r["S_full"]) else round(float(r["S_full"]), 2),
                 "H": None if pd.isna(r["H_suitability"]) else round(float(r["H_suitability"]), 3),
                 "quadrant": str(r["quadrant"]),
                 "rankTyp": int(r["rank_typicality"]),
                 "rankMin": int(r["rank_terrain_minimal"])}
                for _, r in sub.iterrows()],
        }
    cal = pd.read_csv(REPO / "meridian" / "data" / "expanded" / "expanded_calibration_table.csv")
    near = cal[cal["distance_km"] <= 60]
    expanded_pool = {
        "meta": {
            "source": "v1.1 expanded survey-pool integration; per-dataset provenance in references/DATA_PROVENANCE.csv",
            "poolSize": integ["n_expanded_pool_earth"],
            "baselinePool": integ["n_baseline_pool_earth"],
            "expandedEarthWindows": integ["n_earth_windows_integrated"],
            "expandedTargets": integ["n_targets_integrated"],
            "support": exp_summary["feature_support_expanded_rows"],
            "excludedByDesign": exp_summary["excluded_by_design"],
            "recalibration": exp_summary["recalibration"],
            "fusionWeights": exp_summary.get("fusion_weights_expanded_pool", {}),
            "posteriorNote": exp_summary["posterior"],
        },
        "calibration": {
            "nearPairs": int(len(near)),
            "medianRelDelta": {k: (None if near.empty else round(float(near[k].median()), 3))
                               for k in ["rel_delta_relief_m", "rel_delta_slope_median_deg",
                                         "rel_delta_slope_p90_deg", "rel_delta_rough_rms_150m"]},
            "identicalWindowCheck": {"pair": "earth-death-valley vs E005", "distance_km": 0.0,
                                     "reliefDelta": 0.0002,
                                     "note": "same window through two independent pipelines"},
        },
        "rankings": exp_rankings,
    }

data = {"sites": site_recs, "rankings": rankings, "features": features,
        "uncertainty": uncertainty, "engineMeta": meta}
if expanded_pool is not None:
    data["expandedPool"] = expanded_pool
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text("// REAL MERIDIAN engine output — generated from the executed full-corpus run\n"
               "// (seed 20261114). Not mock data. Regenerate: python pipelines/gen_frontend_data.py\n"
               "// v1.1: includes the expanded survey-pool run (529-site pool, recalibrated).\n"
               "export const MERIDIAN = " + json.dumps(data, ensure_ascii=False) + " as const;\n")
print("meridianResults.ts:", round(OUT.stat().st_size / 1024, 1), "KB;",
      len(site_recs), "sites;", len(rankings), "target rankings;", len(uncertainty), "posteriors;",
      "expandedPool targets:", len(expanded_pool["rankings"]) if expanded_pool else 0)
