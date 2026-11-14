"""MERIDIAN engine: orchestrates channels, fusion, uncertainty, consensus,
and the decision plane for one target against the Earth pool."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .channels import ChannelState
from .config import Config
from .consensus import three_arm_consensus
from .data import Corpus
from .fusion import FuseEngine
from .suitability import decision_quadrant, suitability_score
from .taxonomy import Taxonomy


def build_taxonomy(corpus: Corpus, cfg: Config) -> Taxonomy:
    return Taxonomy.from_columns(
        corpus.scalar_columns,
        cfg.wavelength_tags,
        cfg.datum_dependent,
        kappa=cfg.get("kappa"),
    )


def prepare_target(corpus: Corpus, site_id: str) -> pd.Series:
    df = corpus.core
    hit = df[df["site"] == site_id]
    if hit.empty:
        raise KeyError(f"site {site_id} not in corpus")
    row = hit.iloc[0].copy()
    # attach gated proxy values when present
    if corpus.mineralogy is not None and site_id.startswith("L"):
        m = corpus.mineralogy[corpus.mineralogy["site_id"] == site_id]
        if not m.empty and "maficity_rank" in m.columns:
            row["maficity_rank"] = m.iloc[0]["maficity_rank"]
            row["feo_wt_pct"] = m.iloc[0].get("FeO_wt_pct", np.nan)
    return row


class MeridianEngine:
    def __init__(self, corpus: Corpus, cfg: Config | None = None):
        self.corpus = corpus
        self.cfg = cfg or Config()
        self.taxonomy = build_taxonomy(corpus, self.cfg)
        self.pool = corpus.frame("earth").reset_index(drop=True)
        self.proxy_domains = {}
        if corpus.mineralogy is not None and corpus.earth_spectral is not None:
            self.proxy_domains["maficity"] = {
                "table_t": corpus.mineralogy,    # Kaguya MI maficity rank (Moon)
                "table_c": corpus.earth_spectral,  # Sentinel-2 iron-oxide rank (Earth)
            }
        self.proxy_cfg = {"maficity": {"col_t": "maficity_rank", "col_c": "maficity_rank"}}
        self.state = None
        self.engine = None

    def fit_pool(self):
        """Freeze all pool statistics BEFORE targets are scored (leakage contract)."""
        self.state = ChannelState(self.pool, self.taxonomy, self.cfg)
        self.engine = FuseEngine(self.state, self.cfg, self.proxy_domains)
        return self

    def rank(self, target_row: pd.Series, mode: str = "full") -> pd.DataFrame:
        """Rank the full Earth pool for one target under one arm. Returns a table
        with per-candidate D, S, channel shares, suitability and decision quadrant."""
        rows = []
        ids = list(self.state.pool_ids)
        for k, cid in enumerate(ids):
            res = self.engine.pair_distance(target_row, None, k, mode=mode,
                                            proxy_cfg=self.proxy_cfg)
            if mode == "typicality":
                # Y = -2 sum ln u: LARGE Y means unusually close -> ascending val
                val = -res.get("Y", float("nan"))
                d_out, s_out = float("nan"), float("nan")
            else:
                val = res.get("D", float("nan"))
                d_out, s_out = res.get("D"), res.get("S")
            row = {"candidate": cid,
                   "candidate_name": self.pool.iloc[k].get("site_name", ""),
                   "body": self.pool.iloc[k]["body"],
                   "D": d_out, "S": s_out,
                   "val": val, "mode": mode}
            if mode == "full":
                row.update({f"share_{c}": v for c, v in res.get("shares", {}).items()})
                row.update({f"D_{c}": v for c, v in res.get("channels", {}).items()})
                row["posting_factor"] = res.get("posting_factor")
                row["coverage"] = res.get("coverage")
            rows.append(row)
        tab = pd.DataFrame(rows)
        tab["rank"] = tab["val"].fillna(1e9).rank(method="first").astype(int)
        # suitability for Earth candidates
        if "H" not in tab.columns:
            hvals = [suitability_score(self.pool.iloc[k], self.cfg)["H"]
                     for k in range(len(self.pool))]
            tab["H"] = hvals
        if mode == "full":
            tab["quadrant"] = [decision_quadrant(s, h) for s, h in zip(tab["S"], tab["H"])]
        return tab.sort_values("rank").reset_index(drop=True)

    def consensus_rank(self, target_row: pd.Series) -> dict:
        rf = self.rank(target_row, mode="full")
        rt = self.rank(target_row, mode="typicality")
        rm = self.rank(target_row, mode="terrain_minimal")
        rank_full = dict(zip(rf["candidate"], rf["rank"]))
        rank_typ = dict(zip(rt["candidate"], rt["rank"]))
        rank_min = dict(zip(rm["candidate"], rm["rank"]))
        cons = three_arm_consensus(rank_full, rank_typ, rank_min)
        cons["tables"] = {"full": rf, "typicality": rt, "terrain_minimal": rm}
        return cons

    def explain_pair(self, target_row: pd.Series, candidate_id: str) -> dict:
        """Per-pair explanation: channel distances, shares, admissibility notes,
        similar/different feature lists (top contributors)."""
        ids = list(self.state.pool_ids)
        k = ids.index(candidate_id)
        res = self.engine.pair_distance(target_row, None, k, mode="full",
                                        proxy_cfg=self.proxy_cfg)
        st = self.state
        cand = self.pool.iloc[k]
        diffs = {}
        for col in st.live_scalars:
            a = target_row.get(col)
            b = cand.get(col)
            try:
                a, b = float(a), float(b)
            except (TypeError, ValueError):
                continue
            if np.isfinite(a) and np.isfinite(b):
                diffs[col] = (a - b) / max(float(st.scales[col]), 1e-9)
        top_diff = sorted(diffs.items(), key=lambda kv: abs(kv[1]), reverse=True)[:8]
        sim = sorted(diffs.items(), key=lambda kv: abs(kv[1]))[:8]
        return {
            "candidate": candidate_id,
            "D": res.get("D"), "S": res.get("S"),
            "channels": res.get("channels", {}),
            "channel_shares": res.get("shares", {}),
            "posting_factor": res.get("posting_factor"),
            "coverage": res.get("coverage"),
            "most_different_features": dict(top_diff),
            "most_similar_features": dict(sim),
            "target_body": target_row.get("body"),
            "candidate_body": cand["body"],
            "target_posting_m": float(target_row["posting_m"]),
            "candidate_posting_m": float(cand["posting_m"]),
        }
