"""Agreement Navigator: three-arm consensus across method families.

Arms:
  full          — MERIDIAN chance-calibrated 5-channel fusion
  typicality    — null-calibrated Fisher view (CAPER-style evidence ranking)
  terrain_minimal — lineage-faithful terrain arm (RAMS-R/C7 family geometry)

Per target: pairwise Kendall tau between arms, agreement-weighted Borda consensus,
and method-sensitive flags where arms disagree materially.
"""
from __future__ import annotations

import numpy as np
from scipy import stats


def kendall_tau(ranks_a: dict[str, int], ranks_b: dict[str, int]) -> float:
    ids = sorted(set(ranks_a) & set(ranks_b))
    if len(ids) < 3:
        return float("nan")
    a = np.array([ranks_a[i] for i in ids], dtype=float)
    b = np.array([ranks_b[i] for i in ids], dtype=float)
    r = stats.kendalltau(a, b).statistic
    return float(r) if np.isfinite(r) else 0.0


def topk_overlap(r_a: dict, r_b: dict, k: int = 10) -> float:
    """Jaccard overlap of two top-K lists."""
    a = set(sorted(r_a, key=lambda c: r_a[c])[:k])
    b = set(sorted(r_b, key=lambda c: r_b[c])[:k])
    union = a | b
    return len(a & b) / len(union) if union else 0.0


def three_arm_consensus(rank_full: dict, rank_typ: dict, rank_min: dict,
                        top_k: int = 10) -> dict:
    """Agreement-weighted Borda consensus over the three arms, restricted to
    decision-relevant top-K lists (candidates outside an arm's top-K receive
    rank top_k+1). Arm agreement is measured as Jaccard overlap of the top-K
    lists (tau on truncated lists with tie-padding is artifact-prone); full-list
    tau is a diagnostic only: null-calibrated arms compress mid-range differences
    (documented in CALIPER/CAPER), so deep ranks are noise-dominated."""
    arms = {"full": rank_full, "typicality": rank_typ, "terrain_minimal": rank_min}
    ids = sorted(set(rank_full) | set(rank_typ) | set(rank_min))

    def trunc(r):
        order = sorted(r, key=lambda c: r[c])[:top_k]
        return {c: i + 1 for i, c in enumerate(order)}

    t_arms = {k: trunc(r) for k, r in arms.items()}
    agree = {}
    for name, r in arms.items():
        ols = [topk_overlap(r, g, top_k) for gname, g in arms.items() if gname != name]
        agree[name] = float(np.mean(ols)) if ols else 0.0
    eps = 0.05
    w = {k: max(v + eps, 0.05) for k, v in agree.items()}
    tot = sum(w.values())
    w = {k: v / tot for k, v in w.items()}
    consensus = {}
    for cid in ids:
        acc = 0.0
        wsum = 0.0
        for name, r in t_arms.items():
            rk = r.get(cid, top_k + 1)
            acc += w[name] * rk
            wsum += w[name]
        consensus[cid] = acc / wsum
    ordered = sorted(ids, key=lambda c: (consensus[c], c))
    ranks = {cid: i + 1 for i, cid in enumerate(ordered)}
    taus = {
        "full_vs_typicality_topk": kendall_tau(t_arms["full"], t_arms["typicality"]),
        "full_vs_terrain_minimal_topk": kendall_tau(t_arms["full"], t_arms["terrain_minimal"]),
        "typicality_vs_terrain_minimal_topk": kendall_tau(t_arms["typicality"], t_arms["terrain_minimal"]),
    }
    overlaps = {
        "full_vs_typicality": topk_overlap(rank_full, rank_typ, top_k),
        "full_vs_terrain_minimal": topk_overlap(rank_full, rank_min, top_k),
        "typicality_vs_terrain_minimal": topk_overlap(rank_typ, rank_min, top_k),
    }
    return {
        "consensus_rank": ranks,
        "consensus_score": consensus,
        "arm_agreement": agree,
        "pairwise_tau_topk": taus,
        "pairwise_overlap_topk": overlaps,
        "weights": w,
        "top_k": top_k,
    }
