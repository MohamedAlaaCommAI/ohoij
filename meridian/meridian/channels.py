"""The five MERIDIAN evidence channels.

Each channel returns a raw distance for a (target, candidate) pair plus a per-pair
coverage dict used by the reliability model. Pool state (scales, profiles, chance
constants, covariance, nulls) is built once per pool by ChannelState and frozen
before targets are scored.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .calibration import (PoolNull, chance_constants, jensen_shannon, ledoit_wolf,
                          mahalanobis_median_null, profile_for_target, robust_scales,
                          smoothed_profiles, wasserstein1)
from .taxonomy import DATUM_DEPENDENT, DISTRIBUTION, UNIVERSAL, WAVELENGTH_TAGGED, Taxonomy

HIST_COLS = [f"slope_hist_{i:02d}" for i in range(16)]
SHAPE_COLS = ["elev_shape_q05", "elev_shape_q10", "elev_shape_q25",
              "elev_shape_q50", "elev_shape_q75", "elev_shape_q90", "elev_shape_q95"]


class ChannelState:
    """Frozen pool state shared by all channels. Rebuilt by the jackknife posterior."""

    def __init__(self, pool: pd.DataFrame, taxonomy: Taxonomy, cfg):
        self.pool = pool.reset_index(drop=True)
        self.tax = taxonomy
        self.cfg = cfg
        n = len(pool)
        self.pool_ids = pool["site"].tolist()
        self.postings = pool["posting_m"].to_numpy(dtype=float)
        self.valid_frac = pool["valid_frac"].to_numpy(dtype=float)
        self.bodies = pool["body"].tolist()

        # C2/C3 scalar layer
        self.scalars = [c for c in pool.columns
                        if taxonomy.specs.get(c) is not None
                        and taxonomy.specs[c].cls in (UNIVERSAL, WAVELENGTH_TAGGED)]
        self.scales = robust_scales(pool, self.scalars, cfg.get("scale_floor"))
        self.dead = set(dead_columns_safe(pool, self.scalars))
        self.live_scalars = [c for c in self.scalars if c not in self.dead]

        U, _ = smoothed_profiles(pool, self.live_scalars, self.scales,
                                 cfg.get("smooth_frac"))
        self.U = U
        self.c0 = chance_constants(U)
        self.c0_anchor = (n + 1) / (6.0 * n)

        # C3 whitened process block
        # NaN guard: features with any pool NaN are excluded from the whitened block
        # (documented exclusion; they remain in the profile channel with chance charging).
        pblock = [c for c in cfg.process_block if c in pool.columns and c not in self.dead
                  and pool[c].notna().all()]
        self.process_block = pblock
        med = pool[pblock].median()
        Z = (pool[pblock].to_numpy(dtype=float) - med.to_numpy()) \
            / self.scales.loc[pblock].to_numpy()
        # Robust-clipping guard (audited lineage clips z-scores too; C7v3 used +/-50 sigma):
        # clip at the pool's own 0.5/99.5 percentiles per feature so that a single
        # heavy-tailed site cannot dominate the covariance geometry.
        self.z_clip_lo = np.nanpercentile(Z, 0.5, axis=0)
        self.z_clip_hi = np.nanpercentile(Z, 99.5, axis=0)
        Z = np.clip(Z, self.z_clip_lo, self.z_clip_hi)
        self.Z = Z
        self.Pinv, self.mP = mahalanobis_median_null(Z)
        self.pblock_charges = measured_charges(Z)

        # C4 distribution layer nulls
        hist = pool[HIST_COLS].to_numpy(dtype=float)
        hist_s = hist / np.where(hist.sum(axis=1, keepdims=True) > 0,
                                 hist.sum(axis=1, keepdims=True), 1.0)
        self.hist_matrix = hist_s
        d_hist = pairwise_apply(hist_s, lambda a, b: wasserstein1(a, b))
        self.null_hist = PoolNull(d_hist)
        self.hist_null_median = float(np.median(d_hist))
        # RMS chance level of the raw W1 (chance units for the full-fusion channel)
        self.mu_hist = float(np.sqrt(np.nanmean(d_hist ** 2)))

        if all(c in pool.columns for c in SHAPE_COLS):
            shape = pool[SHAPE_COLS].to_numpy(dtype=float)
            self.shape_matrix = shape
            d_shape = pairwise_apply(shape, _w1_quantile)
            self.null_shape = PoolNull(d_shape)
            self.shape_null_median = float(np.median(d_shape))
            self.mu_shape = float(np.sqrt(np.nanmean(d_shape ** 2)))
        else:
            self.shape_matrix = None
            self.null_shape = None
            self.shape_null_median = None
            self.mu_shape = None

        # C1 regime null (JSD over slope histograms)
        d_regime = pairwise_apply(hist_s, lambda a, b: jensen_shannon(a, b))
        self.null_regime = PoolNull(np.sqrt(np.clip(d_regime, 0, None)))
        self.regime_null_median = float(np.median(np.sqrt(np.clip(d_regime, 0, None))))

    # ---- per-pair channel distances -------------------------------------
    def d_regime(self, t_idx, row_t, c_idx) -> float:
        """C1: sqrt-JSD between slope-class compositions (chance units later)."""
        if t_idx is not None and 0 <= t_idx < len(self.pool):
            p = self.hist_matrix[t_idx]
        else:
            v = row_t[HIST_COLS].to_numpy(dtype=float)
            s = v.sum()
            p = v / s if s > 0 else v
        q = self.hist_matrix[c_idx]
        jsd = jensen_shannon(p, q)
        return float(np.sqrt(max(jsd, 0.0)))

    def d_profile(self, t_idx, row_t, c_idx, body_t=None, body_c=None,
                  posting_t=None, posting_c=None) -> tuple[float, float, int]:
        """C2: chance-normalized mean squared profile difference with pairwise
        admission enforced (the audited three-valued semantics):
          - admissible + finite      -> compared
          - admissible + NaN         -> charged at chance expectation
          - inadmissible (wavelength/datum cross-body) -> excluded from both
            numerator and denominator (incomparable, not missing)
        Returns (d2_raw, charge_fraction, n_excluded)."""
        ut = self.U[t_idx] if t_idx is not None and 0 <= t_idx < len(self.pool) else None
        if ut is None:
            ut = profile_for_target(self.pool, self.live_scalars, self.scales,
                                    self.cfg.get("smooth_frac"), target_values=row_t)
        uc = self.U[c_idx]
        if body_t is None:
            body_t = str(row_t.get("body", "earth"))
        if body_c is None:
            body_c = self.bodies[c_idx]
        if posting_t is None:
            posting_t = float(row_t["posting_m"]) if t_idx is None else self.postings[t_idx]
        if posting_c is None:
            posting_c = float(self.postings[c_idx])
        num = 0.0
        den = 0
        charges = 0.0
        excluded = 0
        for k, col in enumerate(self.live_scalars):
            ok, reason = self.tax.admit(col, body_t, body_c, posting_t, posting_c)
            if not ok:
                excluded += 1
                continue
            a, b = ut[k], uc[k]
            if np.isfinite(a) and np.isfinite(b):
                num += (a - b) ** 2 / max(self.c0[k], 1e-9)
                den += 1
            else:
                charges += self.cfg.get("charge_chance")
                den += 1
        if den == 0:
            return float("nan"), 0.0, excluded
        return float((num + charges) / den), charges / den, excluded

    def d_whitened(self, t_idx, row_t, c_idx, posting_t, posting_c,
                   extent_t=None, extent_c=None) -> tuple[float, float]:
        """C3: support-gated whitened process distance in chance units.
        Wavelength-tagged process features enter only when both postings resolve
        them (pairwise support enforcement); unresolvable ones are excluded from
        numerator and denominator (not charged, not compared).
        """
        if t_idx is not None and 0 <= t_idx < len(self.pool):
            zt = self.Z[t_idx]
        else:
            med = self.pool[self.process_block].median()
            zt = ((row_t[self.process_block].astype(float) - med)
                  / self.scales.loc[self.process_block].to_numpy()).to_numpy()
            zt = np.clip(zt, self.z_clip_lo, self.z_clip_hi)
            zt = np.nan_to_num(zt, nan=0.0)
        zc = self.Z[c_idx]

        cols = self.process_block
        idx = list(range(len(cols)))
        # support gate for wavelength-tagged members of the process block
        gated_out = []
        for j, col in enumerate(cols):
            spec = self.tax.specs.get(col)
            if spec is not None and spec.cls == WAVELENGTH_TAGGED:
                ok, _ = self.tax.admit(col, "x", "y", posting_t, posting_c,
                                       extent_t, extent_c)
                if not ok:
                    gated_out.append(j)
        if gated_out:
            keep = [j for j in idx if j not in gated_out]
        else:
            keep = idx
        delta = zt[keep] - zc[keep]
        Psub = self.Pinv[np.ix_(keep, keep)]
        d2 = float(delta @ Psub @ delta) / self.mP ** 2
        return float(max(d2, 0.0)), len(gated_out)

    def d_distribution(self, t_idx, row_t, c_idx) -> dict:
        """C4: exact W1 on slope histogram + elevation-shape quantiles.
        Returns raw distances (hist_d, shape_d), their pool-null evidences
        (hist_u, shape_u in [0,1]; small = unusually close), and the chance-unit
        composite distance used by full fusion."""
        out = {}
        if t_idx is not None and 0 <= t_idx < len(self.pool):
            pt = self.hist_matrix[t_idx]
            st = self.shape_matrix[t_idx] if self.shape_matrix is not None else None
        else:
            v = row_t[HIST_COLS].to_numpy(dtype=float)
            s = v.sum()
            pt = v / s if s > 0 else v
            st = row_t[SHAPE_COLS].to_numpy(dtype=float) if self.shape_matrix is not None else None
        w1h = wasserstein1(pt, self.hist_matrix[c_idx])
        out["hist_u"] = self.null_hist.u(w1h)
        out["hist_d"] = w1h
        comps = [w1h / max(self.mu_hist, 1e-9)]
        if st is not None and self.shape_matrix is not None:
            w1s = _w1_quantile(st, self.shape_matrix[c_idx])
            out["shape_u"] = self.null_shape.u(w1s)
            out["shape_d"] = w1s
            comps.append(w1s / max(self.mu_shape, 1e-9))
        else:
            out["shape_u"] = None
            out["shape_d"] = None
        out["d_chance"] = float(np.sqrt(np.mean(np.asarray(comps) ** 2)))
        return out

    def d_proxy(self, row_t, c_idx, table_t: pd.DataFrame, col_t: str,
                table_c: pd.DataFrame, col_c: str,
                site_col: str = "site_id") -> float | None:
        """C5: gated ordinal proxy distance via within-table percentile geometry.
        The target's value is looked up in table_t (its own body's table), the
        candidate's in table_c; each is converted to a percentile within its own
        support; the distance is the percentile difference. Defined only when both
        lookups succeed (never charged; the gate reports the exclusion)."""
        tid = row_t["site"]
        cid = self.pool_ids[c_idx]
        try:
            sub_t = table_t.set_index(site_col)
            sub_c = table_c.set_index(site_col)
        except KeyError:
            return None
        if tid not in sub_t.index or cid not in sub_c.index:
            return None
        try:
            vt = float(sub_t.loc[tid, col_t])
            vc = float(sub_c.loc[cid, col_c])
        except (TypeError, ValueError, KeyError):
            return None
        if not (np.isfinite(vt) and np.isfinite(vc)):
            return None
        vt_support = pd.to_numeric(sub_t[col_t], errors="coerce").dropna().to_numpy(float)
        vc_support = pd.to_numeric(sub_c[col_c], errors="coerce").dropna().to_numpy(float)
        if vt_support.size < 8 or vc_support.size < 8:
            return None
        rt = float((vt_support < vt).mean())
        rc = float((vc_support < vc).mean())
        return float(abs(rt - rc))


def measured_charges(Z: np.ndarray) -> np.ndarray:
    """Caper heritage: pool-measured per-feature expected squared disagreement
    (median over pairs of the standardized difference), replacing the inherited P=3."""
    n, f = Z.shape
    iu = np.triu_indices(n, k=1)
    D = Z[iu[0]] - Z[iu[1]]
    return np.median(D ** 2, axis=0)


def pairwise_apply(M: np.ndarray, fn) -> np.ndarray:
    n = M.shape[0]
    iu = np.triu_indices(n, k=1)
    return np.array([fn(M[i], M[j]) for i, j in zip(*iu)])


def _w1_quantile(a: np.ndarray, b: np.ndarray) -> float:
    """W1 between quantile representations on the fixed probability grid."""
    p = np.linspace(0.05, 0.95, len(a))
    return float(np.trapezoid(np.abs(a - b), p))


def dead_columns_safe(pool: pd.DataFrame, columns: list[str]) -> list[str]:
    from .calibration import dead_columns
    return dead_columns(pool, columns)
