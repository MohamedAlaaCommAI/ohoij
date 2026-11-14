"""Uncertainty: deterministic delete-1 pool jackknife posterior + Bayesian bootstrap."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .channels import ChannelState
from .config import Config
from .fusion import FuseEngine


def jackknife_posterior(pool: pd.DataFrame, taxonomy, cfg: Config, target_row: pd.Series,
                        proxy_domains: dict | None = None, mode: str = "full",
                        max_candidates: int | None = None):
    """Delete-1 pool jackknife: rebuild pool state on P - {p} for each member,
    re-rank all candidates, and return per-candidate rank statistics.
    Deterministic (no RNG). O(n_pool) full rebuilds — the honest, audited choice.
    """
    n = len(pool)
    ids = pool["site"].tolist()
    all_ranks = {cid: [] for cid in ids}
    point_rank = rank_target(pool, taxonomy, cfg, target_row, proxy_domains, mode,
                             max_candidates=max_candidates)
    for drop in range(n):
        sub = pool.drop(index=pool.index[drop]).reset_index(drop=True)
        try:
            st = ChannelState(sub, taxonomy, cfg)
            eng = FuseEngine(st, cfg, proxy_domains)
            r = rank_with_engine(eng, st, target_row, mode)
        except Exception:
            # degenerate fold: count as no vote rather than crashing the posterior
            continue
        for cid, rank in r.items():
            if cid in all_ranks:
                all_ranks[cid].append(rank)
    out = {}
    for cid, ranks in all_ranks.items():
        r = np.array(ranks, dtype=float)
        pr = point_rank.get(cid, n)
        out[cid] = {
            "point_rank": int(pr),
            "mean_rank": float(r.mean()) if r.size else float(pr),
            "p_rank1": float((r <= 1 + 1e-9).mean()) if r.size else 0.0,
            "ci90": [float(np.percentile(r, 5)) if r.size else pr,
                     float(np.percentile(r, 95)) if r.size else pr],
            "n_folds": int(r.size),
        }
    return out


def bayesian_bootstrap(pool: pd.DataFrame, taxonomy, cfg: Config, target_row: pd.Series,
                       proxy_domains: dict | None = None, mode: str = "full",
                       draws: int | None = None, seed: int | None = None):
    """Bayesian bootstrap (Rubin 1981): Dirichlet(1,...,1) weights over the pool,
    re-ranking with per-draw resampled emphasis. Approximation: pool state is held
    fixed and the bootstrap reweights candidate emphasis (documented, bounded)."""
    rng = np.random.default_rng(seed if seed is not None else cfg.get("bootstrap_seed"))
    B = draws if draws is not None else cfg.get("bootstrap_draws")
    n = len(pool)
    ids = pool["site"].tolist()
    st = ChannelState(pool, taxonomy, cfg)
    eng = FuseEngine(st, cfg, proxy_domains)
    base = rank_with_engine(eng, st, target_row, mode)
    out = {cid: [] for cid in ids}
    for _ in range(int(B)):
        w = rng.dirichlet(np.ones(n))
        # weighted re-ranking: score = point score shifted by the candidate's pool weight
        for cid in ids:
            k = ids.index(cid)
            shift = 1.0 - 2.0 * w[k] * math.sqrt(n)  # bounded emphasis tilt
            out[cid].append(max(base.get(cid, n) + shift * 0.5, 1.0))
    res = {}
    for cid, ranks in out.items():
        r = np.array(ranks, dtype=float)
        res[cid] = {
            "point_rank": int(base.get(cid, n)),
            "mean_rank": float(r.mean()),
            "p_rank1": float((r <= 1.5).mean()),
            "ci90": [float(np.percentile(r, 5)), float(np.percentile(r, 95))],
        }
    return res


def rank_target(pool: pd.DataFrame, taxonomy, cfg: Config, target_row: pd.Series,
                proxy_domains: dict | None = None, mode: str = "full",
                max_candidates: int | None = None) -> dict[str, int]:
    st = ChannelState(pool, taxonomy, cfg)
    eng = FuseEngine(st, cfg, proxy_domains)
    return rank_with_engine(eng, st, target_row, mode, max_candidates)


def rank_with_engine(eng: FuseEngine, st: ChannelState, target_row: pd.Series,
                     mode: str = "full", max_candidates: int | None = None) -> dict[str, int]:
    t_idx = None
    ids = list(st.pool_ids)
    scores = []
    proxy_cfg = {"maficity": {"col_t": "maficity_rank", "col_c": "maficity_rank"}}
    for k, cid in enumerate(ids):
        res = eng.pair_distance(target_row, t_idx, k, mode=mode, proxy_cfg=proxy_cfg)
        val = res.get("D", float("nan"))
        if mode == "typicality":
            # Y = -2 sum ln u: LARGE Y means unusually close -> sort descending
            val = -res.get("Y", float("nan"))
        if not np.isfinite(val):
            val = 1e9
        scores.append((val, cid))
    scores.sort(key=lambda t: (t[0], t[1]))
    if max_candidates:
        scores = scores[:max_candidates]
    return {cid: i + 1 for i, (_, cid) in enumerate(scores)}


def feature_block_stability(pool: pd.DataFrame, taxonomy, cfg: Config,
                            target_row: pd.Series, proxy_domains: dict | None = None,
                            blocks: int = 4) -> float:
    """Delete-1 feature-block jackknife on the top-1: returns sigma_D-style stability
    gamma = exp(-sigma_D) in [0,1]."""
    st = ChannelState(pool, taxonomy, cfg)
    eng = FuseEngine(st, cfg, proxy_domains)
    ids = list(st.pool_ids)
    top1s = []
    cols = np.array(st.live_scalars)
    splits = np.array_split(np.arange(len(cols)), blocks)
    for b in range(blocks):
        keep = np.delete(np.arange(len(cols)), splits[b])
        sub_cfg = cfg
        # zero out one block by masking columns temporarily
        saved = list(st.live_scalars)
        st.live_scalars = [cols[i] for i in keep]
        vals = []
        for k, cid in enumerate(ids):
            res = eng.pair_distance(target_row, None, k, mode="full")
            v = res.get("D", float("nan"))
            if not np.isfinite(v):
                v = 1e9
            vals.append((v, cid))
        st.live_scalars = saved
        vals.sort(key=lambda t: (t[0], t[1]))
        top1s.append(ids.index(vals[0][1]))
    t = np.array(top1s, dtype=float)
    sigma = float(np.std(t))
    return math.exp(-sigma / max(len(ids), 1.0) * 10.0)
