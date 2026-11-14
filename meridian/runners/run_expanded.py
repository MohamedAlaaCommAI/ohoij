"""MERIDIAN expanded-pool run (v1.1) — expanded survey-pool integration.

Runs the UNCHANGED MERIDIAN engine with the pool state (scales, percentile profiles,
chance constants, whitening, weights) recomputed on the EXPANDED Earth pool
(60 baseline sites + 469 expanded survey windows) and ranks 87 targets
(75 baseline lunar/Martian + 12 high-resolution planetary targets) against it.

Feature support on expanded-pool rows is reduced by design to the definition-verified
shared subset: relief_m, slope_median_deg, slope_p90_deg, rough_rms_150m and the
16-bin slope histogram (weighted rebin of the source build's 90 x 1-degree bins). MERIDIAN's
three-valued admission charges every other feature at the chance distance for
expanded-pool pairs, so no imputation and no math changes occur anywhere.

Outputs (runs_expanded/): rankings_expanded.csv, consensus_expanded.csv,
expansion_summary.json, baseline_vs_expanded_overlap.csv.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
sys_path = str(_Path(__file__).resolve().parents[1])
if sys_path not in _sys.path:
    _sys.path.insert(0, sys_path)

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from meridian.config import Config
from meridian.data import load_corpus
from meridian.engine import MeridianEngine, prepare_target

FLAGSHIPS = ["L018", "L001", "L002", "L022", "M001", "M002"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="runs_expanded")
    ap.add_argument("--data-root", default=None,
                    help="override data root (default: packaged data/ next to the meridian package)")
    ap.add_argument("--supp", default=None,
                    help="supplementary matrix filename override (default: none for expanded run)")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    corpus = load_corpus(args.data_root, core_filename="expanded_corpus.csv")
    n_pool = int((corpus.core["body"] == "earth").sum())
    n_expanded = int((corpus.core["extraction"].astype(str).str.startswith("expanded_ingest")).sum())
    targets = [s for s in corpus.core["site"]
               if s.startswith(("L", "M", "moon-", "mars-"))]
    print(f"pool={n_pool} (expanded windows={n_expanded}), targets={len(targets)}", flush=True)

    cfg = Config()
    eng = MeridianEngine(corpus, cfg).fit_pool()

    rows, cons_rows = [], []
    t0 = time.time()
    for tid in targets:
        t = prepare_target(corpus, tid)
        cons = eng.consensus_rank(t)
        rf = cons["tables"]["full"]
        rt = cons["tables"]["typicality"]
        rm = cons["tables"]["terrain_minimal"]
        for _, r in rf.iterrows():
            rows.append({
                "target": tid, "target_body": t["body"], "candidate": r["candidate"],
                "candidate_name": r.get("candidate_name", ""),
                "rank_full": int(r["rank"]), "D_full": r["D"], "S_full": r["S"],
                "H_suitability": r["H"], "quadrant": r["quadrant"],
                "rank_typicality": int(rt[rt["candidate"] == r["candidate"]]["rank"].iloc[0]),
                "rank_terrain_minimal": int(rm[rm["candidate"] == r["candidate"]]["rank"].iloc[0]),
                "consensus_rank": cons["consensus_rank"][r["candidate"]],
            })
        top1 = rf.iloc[0]
        cons_rows.append({
            "target": tid, "target_body": t["body"],
            "top1_full": top1["candidate"], "S_top1": top1["S"],
            "top1_typ": rt.iloc[0]["candidate"], "top1_min": rm.iloc[0]["candidate"],
            "top1_consensus": min(cons["consensus_rank"], key=cons["consensus_rank"].get),
        })
        if tid in FLAGSHIPS or str(tid).startswith(("moon-", "mars-")):
            print(f"  {tid}: top1={top1['candidate']} S={top1['S']:.1f}", flush=True)

    rankings = pd.DataFrame(rows)
    rankings.to_csv(out / "rankings_expanded.csv", index=False)
    cons_tab = pd.DataFrame(cons_rows)
    cons_tab.to_csv(out / "consensus_expanded.csv", index=False)

    # baseline vs expanded overlap (top-10) using the shipped baseline rankings
    overlap_rows = []
    base_p = Path(__file__).resolve().parents[1] / "data" / "baseline_runs" / "rankings_full_corpus.csv"
    if base_p.exists():
        base = pd.read_csv(base_p)
        for _, cr in cons_tab.iterrows():
            b = base[base["target"] == cr["target"]].nsmallest(10, "rank_full")["candidate"]
            e = rankings[(rankings["target"] == cr["target"])].nsmallest(10, "rank_full")["candidate"]
            inter = len(set(b) & set(e))
            overlap_rows.append({
                "target": cr["target"],
                "baseline_top10": ";".join(b.astype(str)),
                "expanded_top10": ";".join(e.astype(str)),
                "top1_baseline": b.iloc[0] if len(b) else "",
                "top1_expanded": cr["top1_full"],
                "top1_agreement": int(b.iloc[0] == cr["top1_full"]) if len(b) else 0,
                "jaccard_top10": inter / (20 - inter),
            })
        pd.DataFrame(overlap_rows).to_csv(out / "baseline_vs_expanded_overlap.csv", index=False)

    weights = getattr(getattr(eng, "engine", eng), "core_weights", {})
    summary = {
        "run": "meridian_expanded_v1.1",
        "integration_note": "v1.1 expanded survey-pool integration; dataset provenance: references/DATA_PROVENANCE.csv",
        "pool_size": n_pool,
        "pool_expanded_windows": n_expanded,
        "n_targets": len(targets),
        "runtime_s": round(time.time() - t0, 1),
        "s_per_target": round((time.time() - t0) / len(targets), 3),
        "feature_support_expanded_rows": ["relief_m", "slope_median_deg", "slope_p90_deg",
                                           "rough_rms_150m", "slope_hist_00..15"],
        "excluded_by_design": ["hypsometric_integral (definition mismatch)",
                                "all further core features (charged at chance per admission)",
                                "C5 gated proxies (EMIT classes not calibrated to Kaguya maficity)"],
        "recalibration": "pool state (scales, profiles, chance constants, whitening, weights) "
                          "recomputed on the 529-site expanded pool; engine math unchanged",
        "posterior": "delete-1 jackknife not run on the expanded pool (529 folds; baseline "
                      "posteriors remain the validated uncertainty capability)",
        "fusion_weights_expanded_pool": weights,
        "top1_counts": cons_tab.groupby("target_body")["top1_full"].first().to_dict(),
    }
    json.dump(summary, open(out / "expansion_summary.json", "w"), indent=1)
    print("done ->", out)


if __name__ == "__main__":
    main()
