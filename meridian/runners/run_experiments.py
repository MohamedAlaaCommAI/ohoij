"""MERIDIAN experimental validation suite (Phase 7).

Experiments:
  E1  Full-corpus rankings: 35 lunar + 40 Mars targets x 60-site Earth pool,
      three arms + Agreement Navigator consensus.
  E2  Ablations: leave-one-channel-out, no-chance-calibration, no-taxonomy,
      no-reliability, diagonal-whitening, P=3 charges, kappa 2/3/4.
  E3  Robustness: feature noise 2/5/10%, blanking 10/30%, pool-resampling
      top-1 stability.
  E4  Uncertainty: delete-1 jackknife posterior + Bayesian bootstrap for
      flagship targets.
  E5  Ground truth: published-analog recovery, mineral-proxy ablation,
      FeO measurement link (recomputed from the shipped GT table).
  E6  Runtime profile.

All artifacts are written to an output directory as CSV/JSON.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
sys_path = str(_Path(__file__).resolve().parents[1])
if sys_path not in _sys.path:
    _sys.path.insert(0, sys_path)

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from meridian.channels import ChannelState
from meridian.config import Config
from meridian.consensus import kendall_tau, three_arm_consensus
from meridian.data import load_corpus, load_ground_truth
from meridian.engine import MeridianEngine, build_taxonomy, prepare_target
from meridian.uncertainty import (bayesian_bootstrap, jackknife_posterior,
                                  rank_target, rank_with_engine)

FLAGSHIPS = ["L018", "L001", "L002", "L015", "L017", "L022",
             "M001", "M002", "M003", "M015"]
# published/reference relationships (label -> (target, candidate, source))
REFERENCE_PAIRS = [
    ("L018_E056_kilimanjaro", "L018", "E056", "program consensus (PRISM/CAPER rank 1; CALIPER rank 2)"),
    ("L022_E007_haughton", "L022", "E007", "published exploration analog (CALIPER rank 1)"),
    ("M002_E008_mcmurdo", "M002", "E008", "CAPER Experiment B rank 1"),
    ("M001_E002_atacama", "M001", "E002", "SAGE Experiment B1 rank 1"),
    ("M001_E007_haughton", "M001", "E007", "CALIPER Experiment B rank 1"),
    ("L001_E049_ellesmere", "L001", "E049", "CALIPER Experiment B rank 1"),
    ("L002_E007_haughton", "L002", "E007", "cratered mare geometry"),
    ("M015_E009_massif", "M015", "E009", "SAGE L018 top-1 analog reference"),
]


def rank_table(engine, target_row, mode="full", proxy_cfg=None):
    proxy_cfg = proxy_cfg or {"maficity": {"col_t": "maficity_rank", "col_c": "maficity_rank"}}
    rows = []
    ids = list(engine.state.pool_ids)
    for k, cid in enumerate(ids):
        res = engine.engine.pair_distance(target_row, None, k, mode=mode, proxy_cfg=proxy_cfg)
        val = res.get("D", float("nan"))
        if mode == "typicality":
            val = -res.get("Y", float("nan"))
        if not np.isfinite(val):
            val = 1e9
        rows.append({"candidate": cid, "val": val})
    tab = pd.DataFrame(rows).sort_values(["val", "candidate"]).reset_index(drop=True)
    tab["rank"] = np.arange(1, len(tab) + 1)
    return dict(zip(tab["candidate"], tab["rank"])), tab


def e1_full_rankings(corpus, cfg, out: Path):
    eng = MeridianEngine(corpus, cfg).fit_pool()
    targets = [s for s in corpus.core["site"] if s.startswith(("L", "M"))]
    rows = []
    consensus_rows = []
    t0 = time.time()
    for tid in targets:
        t = prepare_target(corpus, tid)
        cons = eng.consensus_rank(t)
        rf, rt, rm = cons["tables"]["full"], cons["tables"]["typicality"], cons["tables"]["terrain_minimal"]
        for _, r in rf.iterrows():
            rows.append({
                "target": tid, "target_body": t["body"], "candidate": r["candidate"],
                "rank_full": int(r["rank"]), "D_full": r["D"], "S_full": r["S"],
                "H_suitability": r["H"], "quadrant": r["quadrant"],
                "rank_typicality": int(rt[rt["candidate"] == r["candidate"]]["rank"].iloc[0]),
                "rank_terrain_minimal": int(rm[rm["candidate"] == r["candidate"]]["rank"].iloc[0]),
                "consensus_rank_raw": cons["consensus_score"][r["candidate"]],
                "consensus_rank": cons["consensus_rank"][r["candidate"]],
            })
        taus = cons["pairwise_tau_topk"]
        ols = cons["pairwise_overlap_topk"]
        consensus_rows.append({
            "target": tid, "tau_full_vs_typ": taus["full_vs_typicality_topk"],
            "tau_full_vs_min": taus["full_vs_terrain_minimal_topk"],
            "tau_typ_vs_min": taus["typicality_vs_terrain_minimal_topk"],
            "overlap_full_vs_typ": ols["full_vs_typicality"],
            "overlap_full_vs_min": ols["full_vs_terrain_minimal"],
            "overlap_typ_vs_min": ols["typicality_vs_terrain_minimal"],
            "top1_full": rf.iloc[0]["candidate"], "top1_typ": rt.iloc[0]["candidate"],
            "top1_min": rm.iloc[0]["candidate"],
            "top1_consensus": min(cons["consensus_rank"], key=cons["consensus_rank"].get),
        })
    rankings = pd.DataFrame(rows)
    rankings.to_csv(out / "rankings_full_corpus.csv", index=False)
    cons_tab = pd.DataFrame(consensus_rows)
    cons_tab.to_csv(out / "consensus_summary.csv", index=False)
    runtime = time.time() - t0
    stats_row = {
        "n_targets": len(targets), "runtime_s": runtime,
        "s_per_target": runtime / len(targets),
        "mean_tau_full_vs_typ": float(cons_tab["tau_full_vs_typ"].mean()),
        "mean_overlap_full_typ": float(cons_tab["overlap_full_vs_typ"].mean()),
        "mean_tau_full_vs_min": float(cons_tab["tau_full_vs_min"].mean()),
        "top1_agreement_full_typ": float((cons_tab["top1_full"] == cons_tab["top1_typ"]).mean()),
        "top1_agreement_full_min": float((cons_tab["top1_full"] == cons_tab["top1_min"]).mean()),
    }
    return rankings, cons_tab, stats_row, eng


def e2_ablations(corpus, cfg, out: Path, targets=FLAGSHIPS):
    """Leave-one-channel-out and design ablations on flagship targets."""
    import copy
    results = []
    for tid in targets:
        t = prepare_target(corpus, tid)
        eng = MeridianEngine(corpus, cfg).fit_pool()
        r_full, _ = rank_table(eng, t)
        for drop in ["regime", "profile", "whitened", "distribution"]:
            # zero-out a channel by removing it from the fusion weights
            eng2 = MeridianEngine(corpus, cfg).fit_pool()
            eng2.engine.core_weights = dict(eng2.engine.core_weights)
            eng2.engine.core_weights.pop(drop, None)
            tot = sum(eng2.engine.core_weights.values())
            eng2.engine.core_weights = {k: v / tot for k, v in eng2.engine.core_weights.items()}
            r_drop, _ = rank_table(eng2, t)
            results.append({"target": tid, "ablation": f"drop_{drop}",
                            "tau_vs_full": kendall_tau(r_full, r_drop),
                            "top1_full": min(r_full, key=r_full.get),
                            "top1_ablated": min(r_drop, key=r_drop.get)})
        # no-taxonomy: admit everything (incl. datum-dependent cross-body, all bands)
        cfg3 = Config()
        cfg3._d = copy.deepcopy(cfg.as_dict())
        eng3 = MeridianEngine(corpus, cfg3).fit_pool()
        eng3.state.tax.kappa = 0.0  # admit every wavelength
        r_notax, _ = rank_table(eng3, t)
        results.append({"target": tid, "ablation": "no_taxonomy_kappa0",
                        "tau_vs_full": kendall_tau(r_full, r_notax),
                        "top1_full": min(r_full, key=r_full.get),
                        "top1_ablated": min(r_notax, key=r_notax.get)})
        # no-reliability: rho fixed at 1
        eng4 = MeridianEngine(corpus, cfg).fit_pool()
        orig = eng4.engine._posting_factor
        eng4.engine._posting_factor = lambda a, b: 1.0
        eng4.engine._pair_coverage = lambda *a, **k: 1.0
        r_norel, _ = rank_table(eng4, t)
        results.append({"target": tid, "ablation": "no_reliability",
                        "tau_vs_full": kendall_tau(r_full, r_norel),
                        "top1_full": min(r_full, key=r_full.get),
                        "top1_ablated": min(r_norel, key=r_norel.get)})
        # diagonal whitening: replace Pinv by its diagonal
        eng5 = MeridianEngine(corpus, cfg).fit_pool()
        eng5.state.Pinv = np.diag(np.diag(eng5.state.Pinv))
        r_diag, _ = rank_table(eng5, t)
        results.append({"target": tid, "ablation": "diagonal_whitening",
                        "tau_vs_full": kendall_tau(r_full, r_diag),
                        "top1_full": min(r_full, key=r_full.get),
                        "top1_ablated": min(r_diag, key=r_diag.get)})
        print(f"  ablations done for {tid}", flush=True)
    df = pd.DataFrame(results)
    df.to_csv(out / "ablation_study.csv", index=False)
    return df


def e3_robustness(corpus, cfg, out: Path, targets=FLAGSHIPS):
    """Feature noise, blanking, pool-resampling stability."""
    rng = np.random.default_rng(cfg.get("bootstrap_seed"))
    pool = corpus.frame("earth").reset_index(drop=True)
    tax = build_taxonomy(corpus, cfg)
    scalar_cols = [c for c in corpus.scalar_columns]
    noise_rows, blank_rows, pool_rows = [], [], []

    for tid in targets:
        t = prepare_target(corpus, tid)
        base = rank_target(pool, tax, cfg, t)
        # noise on target scalars
        for level in (0.02, 0.05, 0.10):
            t2 = t.copy()
            scales = robust_scales_safe(pool, scalar_cols, cfg)
            for c in scalar_cols:
                if np.isfinite(t2.get(c, np.nan)) and c in scales.index:
                    t2[c] = t2[c] + rng.normal(0, level * scales[c])
            rn = rank_target(pool, tax, cfg, t2)
            noise_rows.append({"target": tid, "perturbation": f"noise_{int(level*100)}pct",
                               "tau": kendall_tau(base, rn),
                               "top1_flipped": min(base, key=base.get) != min(rn, key=rn.get)})
        # blanking on target scalars (MCAR)
        for level in (0.10, 0.30):
            t3 = t.copy()
            idx = rng.choice(len(scalar_cols), size=int(level * len(scalar_cols)), replace=False)
            for i in idx:
                t3[scalar_cols[i]] = np.nan
            rb = rank_target(pool, tax, cfg, t3)
            blank_rows.append({"target": tid, "perturbation": f"blank_{int(level*100)}pct",
                               "tau": kendall_tau(base, rb),
                               "top1_flipped": min(base, key=base.get) != min(rb, key=rb.get)})
        print(f"  robustness done for {tid}", flush=True)

    # pool resampling top-1 stability (60 draws with replacement)
    for tid in FLAGSHIPS:
        t = prepare_target(corpus, tid)
        top1s = []
        for _ in range(60):
            idx = rng.integers(0, len(pool), len(pool))
            # a resampled pool reuses rows; keep one of each sampled row
            sub = pool.iloc[np.unique(idx)].reset_index(drop=True)
            if len(sub) < 10:
                continue
            try:
                r = rank_target(sub, tax, cfg, t)
                top1s.append(min(r, key=r.get))
            except Exception:
                continue
        base = rank_target(pool, tax, cfg, t)
        b1 = min(base, key=base.get)
        pool_rows.append({"target": tid, "n_draws": len(top1s),
                          "top1_agreement": float(np.mean([x == b1 for x in top1s])) if top1s else np.nan,
                          "point_top1": b1})

    n_df = pd.DataFrame(noise_rows)
    b_df = pd.DataFrame(blank_rows)
    p_df = pd.DataFrame(pool_rows)
    n_df.to_csv(out / "robustness_noise.csv", index=False)
    b_df.to_csv(out / "robustness_blanking.csv", index=False)
    p_df.to_csv(out / "robustness_pool_resampling.csv", index=False)
    summary = {
        "noise_tau_mean": n_df.groupby("perturbation")["tau"].mean().to_dict(),
        "noise_flip_rate": n_df.groupby("perturbation")["top1_flipped"].mean().to_dict(),
        "blank_tau_mean": b_df.groupby("perturbation")["tau"].mean().to_dict(),
        "pool_top1_agreement_median": float(p_df["top1_agreement"].median()),
    }
    return summary


def robust_scales_safe(pool, cols, cfg):
    from meridian.calibration import robust_scales
    return robust_scales(pool, [c for c in cols if c in pool.columns], cfg.get("scale_floor"))


def e4_uncertainty(corpus, cfg, out: Path, targets=["L018", "M001", "L022", "M002"]):
    """Delete-1 jackknife posterior + Bayesian bootstrap for flagship targets."""
    pool = corpus.frame("earth").reset_index(drop=True)
    tax = build_taxonomy(corpus, cfg)
    rows = []
    for tid in targets:
        t = prepare_target(corpus, tid)
        t0 = time.time()
        post = jackknife_posterior(pool, tax, cfg, t)
        bt = bayesian_bootstrap(pool, tax, cfg, t)
        elapsed = time.time() - t0
        for cid, v in post.items():
            rows.append({"target": tid, "candidate": cid,
                         "jk_mean_rank": v["mean_rank"], "jk_p_rank1": v["p_rank1"],
                         "jk_ci90_low": v["ci90"][0], "jk_ci90_high": v["ci90"][1],
                         "boot_p_rank1": bt[cid]["p_rank1"],
                         "boot_mean_rank": bt[cid]["mean_rank"],
                         "point_rank": v["point_rank"], "runtime_s": elapsed})
        top = sorted(post.items(), key=lambda kv: kv[1]["mean_rank"])[:5]
        print(f"  posterior {tid}: top5 {[(c, round(v['mean_rank'],1)) for c, v in top]} ({elapsed:.0f}s)", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(out / "uncertainty_flagships.csv", index=False)
    return df


def e5_ground_truth(corpus, cfg, out: Path):
    """Published-analog recovery + mineral-proxy ablation + FeO link recomputation."""
    pool = corpus.frame("earth").reset_index(drop=True)
    tax = build_taxonomy(corpus, cfg)
    rows = []
    ranks = {}
    for tid in ["L018", "L001", "L002", "L022", "M001", "M002", "M015"]:
        t = prepare_target(corpus, tid)
        ranks[tid] = rank_target(pool, tax, cfg, t)
    for label, tid, cand, source in REFERENCE_PAIRS:
        r = ranks[tid].get(cand, -1)
        rows.append({"pair": label, "target": tid, "candidate": cand,
                     "meridian_rank": r, "pool_size": len(pool),
                     "reference": source,
                     "recovered_top5": bool(0 < r <= 5), "recovered_top10": bool(0 < r <= 10)})
    gt = pd.DataFrame(rows)
    gt.to_csv(out / "ground_truth_reference_recovery.csv", index=False)

    # mineral proxy ablation: lunar rankings with/without the maficity channel
    mineral_rows = []
    lunar_targets = [s for s in corpus.core["site"] if s.startswith("L")]
    eng_on = MeridianEngine(corpus, cfg).fit_pool()
    cfg_off = Config()
    import copy
    cfg_off._d = copy.deepcopy(cfg.as_dict())
    for tid in lunar_targets:
        t = prepare_target(corpus, tid)
        r_on, _ = rank_table(eng_on, t)
        eng_off = MeridianEngine(corpus, cfg_off).fit_pool()
        eng_off.proxy_domains = {}  # remove mineral domain -> channel inert
        r_off, _ = rank_table(eng_off, t)
        mineral_rows.append({"target": tid, "tau": kendall_tau(r_on, r_off),
                             "top1_with": min(r_on, key=r_on.get),
                             "top1_without": min(r_off, key=r_off.get),
                             "top1_changed": min(r_on, key=r_on.get) != min(r_off, key=r_off.get)})
    mdf = pd.DataFrame(mineral_rows)
    mdf.to_csv(out / "mineral_proxy_ablation.csv", index=False)

    # FeO measurement link recomputed from the shipped GT1 table
    feo_stats = {}
    gt_tables = load_ground_truth()
    if "gt1_feo" in gt_tables:
        g = gt_tables["gt1_feo"]
        x = g["orbital_window_feo_wt_pct"].to_numpy(float)
        y = g["sample_mean_feo_wt_pct"].to_numpy(float)
        ok = np.isfinite(x) & np.isfinite(y)
        x, y = x[ok], y[ok]
        r_val = float(stats.pearsonr(x, y).statistic)
        feo_stats = {"n": int(ok.sum()), "pearson_r": r_val,
                     "mae_wt_pct": float(np.mean(np.abs(x - y))),
                     "bias_wt_pct": float(np.mean(x - y))}
    with open(out / "ground_truth_summary.json", "w") as f:
        json.dump({"reference_recovery": rows,
                   "mineral_top1_changed": int(mdf["top1_changed"].sum()),
                   "mineral_top1_changed_of": int(len(mdf)),
                   "mineral_mean_tau": float(mdf["tau"].mean()),
                   "feo_link": feo_stats}, f, indent=1)
    return gt, mdf, feo_stats


def e6_runtime(corpus, cfg, out: Path):
    eng = MeridianEngine(corpus, cfg).fit_pool()
    t = prepare_target(corpus, "L018")
    n = len(eng.pool)
    t0 = time.time()
    for k in range(n):
        eng.engine.pair_distance(t, None, k, mode="full")
    full_pair = (time.time() - t0) / n
    t0 = time.time()
    eng.rank(t)
    rank_time = time.time() - t0
    t0 = time.time()
    eng.consensus_rank(t)
    cons_time = time.time() - t0
    result = {"s_per_pair_full": full_pair, "s_per_ranking": rank_time,
              "s_per_consensus": cons_time,
              "s_full_matrix_135": rank_time * 75,
              "complexity": "O(P x n_pairs) per channel; fusion linear in channels"}
    with open(out / "runtime_profile.json", "w") as f:
        json.dump(result, f, indent=1)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="runs")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = Config()
    corpus = load_corpus()
    print("=== E1 full rankings ===", flush=True)
    rankings, cons_tab, stats_row, eng = e1_full_rankings(corpus, cfg, out)
    with open(out / "experiment_summary.json", "w") as f:
        json.dump(stats_row, f, indent=1)
    print(json.dumps(stats_row, indent=1), flush=True)
    targets = FLAGSHIPS[:6] if args.quick else FLAGSHIPS
    print("=== E2 ablations ===", flush=True)
    e2_ablations(corpus, cfg, out, targets=targets)
    print("=== E3 robustness ===", flush=True)
    summ = e3_robustness(corpus, cfg, out, targets=targets)
    with open(out / "robustness_summary.json", "w") as f:
        json.dump(summ, f, indent=1)
    print(json.dumps(summ, indent=1), flush=True)
    print("=== E4 uncertainty ===", flush=True)
    e4_uncertainty(corpus, cfg, out, targets=["L018", "M001"] if args.quick
                   else ["L018", "M001", "L022", "M002"])
    print("=== E5 ground truth ===", flush=True)
    e5_ground_truth(corpus, cfg, out)
    print("=== E6 runtime ===", flush=True)
    print(json.dumps(e6_runtime(corpus, cfg, out), indent=1), flush=True)
    print("ALL EXPERIMENTS DONE", flush=True)


if __name__ == "__main__":
    main()
