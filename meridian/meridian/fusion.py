"""MERIDIAN fusion: chance-calibrated, reliability-aware multi-channel fusion.

Pipeline per pair (T, C):
  1. each channel produces a raw distance d_c
  2. chance calibration: D_c = d_c / mu_c, mu_c = mean pool-pair channel distance
     (D_c = 1 means "exactly as different as a random Earth pair" — the unified null)
  3. per-pair reliability rho_c = cov_c * sqrt(vf_T vf_C) * exp(-|ln(posting ratio)|/ln 16)
  4. missing admissible evidence charged at the channel's chance expectation (1.0)
  5. fused D^2 = sum_c w_c rho_c D_c^2 / sum_c w_c rho_c
  6. S = 100 exp(-D); the chance line S_chance = 100/e ~= 36.8

Channel weights w_c are measured complementarity (1 - median |Spearman| between
channel distance columns over pool pairs), normalized — never asserted.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .channels import ChannelState
from .taxonomy import Taxonomy

CHANNELS = ["regime", "profile", "whitened", "distribution", "proxy"]


class FuseEngine:
    def __init__(self, state: ChannelState, cfg, proxy_domains: dict | None = None):
        self.state = state
        self.cfg = cfg
        self.proxy_domains = proxy_domains or {}
        self._measure_weights()

    # ------------------------------------------------------------------
    def _pair_coverage(self, t_idx, row_t, c_idx) -> float:
        vf = self.state.valid_frac
        vf_t = vf[t_idx] if t_idx is not None and 0 <= t_idx < len(vf) else float(row_t["valid_frac"])
        vf_c = vf[c_idx]
        return math.sqrt(max(float(vf_t), 0.0) * max(float(vf_c), 0.0))

    def _posting_factor(self, posting_t: float, posting_c: float) -> float:
        base = self.cfg.get("posting_decay_base", 16.0)
        ratio = max(posting_t, 1e-3) / max(posting_c, 1e-3)
        return math.exp(-abs(math.log(ratio)) / math.log(base))

    def _measure_weights(self):
        """Measure complementarity alphas from pool-pair channel distance columns."""
        st = self.state
        n = len(st.pool)
        cols = {c: [] for c in CHANNELS if c != "proxy"}
        pairs = []
        for a in range(n):
            for b in range(a + 1, n):
                pairs.append((a, b))
        # cap the measurement on a deterministic subsample of pairs for speed
        if len(pairs) > 900:
            step = len(pairs) / 900.0
            pairs = [pairs[int(i * step)] for i in range(900)]
        for (a, b) in pairs:
            pa = st.pool.iloc[a]
            pb = st.pool.iloc[b]
            cols["regime"].append(st.d_regime(a, pa, b))
            d2, _, _ = st.d_profile(a, pa, b, body_t="earth", body_c="earth",
                                    posting_t=pa["posting_m"], posting_c=pb["posting_m"])
            cols["profile"].append(math.sqrt(max(d2, 0.0)))
            d3, _ = st.d_whitened(a, pa, b, pa["posting_m"], pb["posting_m"])
            cols["whitened"].append(math.sqrt(max(d3, 0.0)))
            dc = st.d_distribution(a, pa, b)
            cols["distribution"].append(dc.get("d_chance", float("nan")))
        self.pool_channel_cols = cols
        # chance constants mu_c: RMS pool-pair distance per channel
        # (calibrated in squared space so that the profile channel's c0-normalized
        # distances have mu exactly 1 by construction; D_c = d_c / mu_c then has
        # RMS 1 over pool pairs — the unified random-pair null).
        self.mu = {c: float(np.sqrt(np.nanmean(np.asarray(v, dtype=float) ** 2)))
                   for c, v in cols.items()}
        # complementarity weights over the four core channels
        names = list(cols.keys())
        red = {}
        for c in names:
            reds = []
            for g in names:
                if g != c:
                    from .calibration import spearman_redundancy
                    reds.append(spearman_redundancy(np.array(cols[c]), np.array(cols[g])))
            red[c] = float(np.median(reds)) if reds else 0.0
        inv = {c: max(1.0 - red[c], 0.05) for c in names}
        tot = sum(inv.values())
        self.core_weights = {c: inv[c] / tot for c in names}
        self.redundancy = red

    # ------------------------------------------------------------------
    def pair_distance(self, row_t, t_idx, c_idx, mode="full",
                      proxy_cfg: dict | None = None) -> dict:
        """Compute the fused distance for one pair under an arm configuration.
        mode: full | typicality | terrain_minimal
        Returns dict with channel diagnostics, D, S, reliability terms.
        """
        st = self.state
        pa_body = str(row_t.get("body", "earth"))
        pc_body = st.bodies[c_idx]
        posting_t = float(row_t["posting_m"]) if t_idx is None else st.postings[t_idx]
        posting_c = float(st.postings[c_idx])
        post_fac = self._posting_factor(posting_t, posting_c)
        cov = self._pair_coverage(t_idx, row_t, c_idx)

        d_reg = st.d_regime(t_idx, row_t, c_idx)
        d_prof2, prof_charges, prof_excluded = st.d_profile(
            t_idx, row_t, c_idx, body_t=pa_body, body_c=pc_body,
            posting_t=posting_t, posting_c=posting_c)
        d_white2, gated_out = st.d_whitened(t_idx, row_t, c_idx, posting_t, posting_c)
        dist = st.d_distribution(t_idx, row_t, c_idx)

        # chance calibration
        D_reg = d_reg / max(self.mu["regime"], 1e-9)
        D_prof = math.sqrt(max(d_prof2, 0.0))          # already chance-normalized (c0 units)
        D_white = math.sqrt(max(d_white2, 0.0))        # already chance-normalized (mP units)
        D_dist = dist.get("d_chance", float("nan"))    # raw W1 composite, RMS-calibrated

        # typicality evidences (null-calibrated; small u = unusually close)
        typ_us = [dist.get("hist_u")]
        if dist.get("shape_u") is not None:
            typ_us.append(dist["shape_u"])
        Y_dist = _fisher_combine(typ_us)

        # C5 gated proxy (only when the pair is covered by both proxy tables)
        D_proxy = None
        if proxy_cfg and self.proxy_domains:
            for name, spec in proxy_cfg.items():
                if name in self.proxy_domains:
                    doms = self.proxy_domains[name]
                    if isinstance(doms, dict):
                        dp = st.d_proxy(row_t, c_idx, doms["table_t"], spec["col_t"],
                                        doms["table_c"], spec["col_c"])
                    else:  # single-table convenience form
                        dp = st.d_proxy(row_t, c_idx, doms, spec["col_t"],
                                        doms, spec["col_t"])
                    if dp is not None:
                        # percentile distance 0..1 -> chance units via the uniform
                        # pair expectation E|r1-r2| = 1/3 for independent percentiles
                        Dp = dp / 0.3333
                        D_proxy = Dp if D_proxy is None else max(D_proxy, Dp)

        # arm configurations
        if mode == "typicality":
            us = [self.state.null_hist.u(dist.get("hist_d", float("nan")))]
            if dist.get("shape_d") is not None:
                us.append(self.state.null_shape.u(dist["shape_d"]))
            u_pro = _profile_typicality(st, t_idx, row_t, c_idx)
            us.append(u_pro)
            Y = _fisher_combine(us)
            return {"Y": Y, "p": float("nan"), "channels": {}, "D": float("nan")}

        if mode == "terrain_minimal":
            # lineage-faithful arm: robust scales, family RMS, P=3, no whitening/nulls
            d_lin = _lineage_arm(st, t_idx, row_t, c_idx)
            return {"D": d_lin, "S": 100.0 * math.exp(-d_lin), "channels": {}, "mode": mode}

        # full fusion
        chan = {"regime": D_reg, "profile": D_prof, "whitened": D_white, "distribution": D_dist}
        if D_proxy is not None:
            cap = self.cfg.get("proxy_weight_cap", 0.5)
            chan["proxy"] = D_proxy

        w = dict(self.core_weights)
        if "proxy" in chan:
            # weight-capped proxy channel: renormalize with proxy capped at proxy_weight_cap
            tot_core = sum(w.values())
            w_proxy = min(cap, 1.0) * tot_core
            scale = (tot_core - w_proxy) / tot_core
            w = {c: v * scale for c, v in w.items()}
            w["proxy"] = w_proxy

        num = 0.0
        den = 0.0
        shares = {}
        for c, dval in chan.items():
            if not np.isfinite(dval):
                continue
            wc0 = w.get(c, 0.0)  # weight 0 for channels dropped by ablation
            rho = _channel_rho(c, cov, post_fac, self.cfg.get("rho_floor"),
                               gated_out, prof_excluded)
            wc = wc0 * rho
            num += wc * dval * dval
            den += wc
            shares[c] = wc * dval * dval
        if den <= 0:
            return {"D": float("nan"), "S": 0.0, "channels": chan, "shares": {}}
        D = math.sqrt(num / den)
        shares = {c: v / max(num, 1e-12) for c, v in shares.items()}
        return {"D": D, "S": 100.0 * math.exp(-D), "channels": chan,
                "shares": shares, "posting_factor": post_fac, "coverage": cov}


def _channel_rho(channel: str, cov: float, post_fac: float, floor: float,
                 gated_out: int, prof_excluded: int = 0) -> float:
    """Per-channel reliability: coverage x posting factor; channels dimmed when
    pairwise-inadmissible content was excluded (the comparison is less complete)."""
    rho = cov * post_fac
    if channel == "whitened" and gated_out:
        rho *= math.exp(-gated_out / 16.0)
    if channel == "distribution" and gated_out:
        rho *= math.exp(-gated_out / 16.0)
    if channel == "profile" and prof_excluded:
        rho *= math.exp(-prof_excluded / 16.0)
    return max(rho, floor)


def _fisher_to_dist(us: list[float]) -> float:
    """Map Fisher-combined evidence to a distance-like scale in [0, inf):
    Y = -2 sum ln u; distance proxy = sqrt(Y / (2*k)) with chance calibration later."""
    us = [min(max(u, 1e-6), 1.0) for u in us if u is not None]
    if not us:
        return float("nan")
    k = len(us)
    Y = -2.0 * float(np.log(np.asarray(us, dtype=float)).sum())
    return math.sqrt(Y / (2.0 * k))


def _fisher_combine(us: list[float]) -> float:
    us = [min(max(u, 1e-6), 1.0) for u in us if u is not None]
    if not us:
        return float("nan")
    return float(-2.0 * np.log(np.asarray(us, dtype=float)).sum())


def _profile_typicality(st: ChannelState, t_idx, row_t, c_idx) -> float:
    """Closeness typicality of the profile channel: fraction of pool pairs at least
    as close (profile distance <= observed). Small = unusually close."""
    d2, _, _ = st.d_profile(t_idx, row_t, c_idx)
    d = math.sqrt(max(d2, 0.0))
    if not hasattr(st, "_prof_pool_dist"):
        n = len(st.pool)
        vals = []
        for a in range(n):
            for b in range(a + 1, n):
                dd, _, _ = st.d_profile(a, st.pool.iloc[a], b, body_t="earth",
                                        body_c="earth", posting_t=st.postings[a],
                                        posting_c=st.postings[b])
                vals.append(math.sqrt(max(dd, 0.0)))
        st._prof_pool_dist = np.sort(np.array(vals))
    arr = st._prof_pool_dist
    return float((np.searchsorted(arr, d, side="right") + 0.5) / (arr.size + 1))


def _lineage_arm(st: ChannelState, t_idx, row_t, c_idx) -> float:
    """Terrain-minimal lineage-faithful arm (RAMS-R/C7 family): four-term robust
    scales, per-family RMS with the inherited P=3 charge, S = 100 exp(-D)."""
    st_live = st.live_scalars
    zt = row_t[st_live].astype(float)
    zc = st.pool.iloc[c_idx][st_live].astype(float)
    scales = st.scales.loc[st_live]
    num = 0.0
    den = 0.0
    P3 = 3.0
    for col in st_live:
        a, b = zt[col], zc[col]
        s = scales[col]
        if np.isfinite(a) and np.isfinite(b):
            num += ((a - b) / s) ** 2
        else:
            num += P3 ** 2
        den += 1.0
    D = math.sqrt(num / max(den, 1.0))
    return D
