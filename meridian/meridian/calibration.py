"""Calibration layer: robust scales, chance constants, shrinkage covariance,
pool-empirical nulls (PCHIP CDF + Generalized-Pareto tails).

All pool statistics are computed on the Earth pool and frozen BEFORE any target is
scored (leakage-free contract inherited from the audited lineage).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from scipy.interpolate import PchipInterpolator


def robust_scales(pool: pd.DataFrame, columns: list[str], floor: dict) -> pd.Series:
    """Audited four-term robust scale floor:
    s_i = max(IQR, 0.05*std, 0.05*|median|, 1e-3*max|v|, 1e-9) with unit fallback.
    """
    out = {}
    for c in columns:
        v = pool[c].to_numpy(dtype=float)
        v = v[np.isfinite(v)]
        if v.size < 3:
            out[c] = 1.0
            continue
        iqr = float(np.subtract(*np.percentile(v, [75, 25])))
        std = float(np.std(v))
        med = float(np.median(v))
        mx = float(np.max(np.abs(v))) if v.size else 0.0
        s = max(
            iqr,
            floor.get("std", 0.05) * std,
            floor.get("median", 0.05) * abs(med),
            floor.get("maxabs", 1e-3) * mx,
            floor.get("absmin", 1e-9),
        )
        if s < 1e-6:
            s = 1.0
        out[c] = float(s)
    return pd.Series(out)


def dead_columns(pool: pd.DataFrame, columns: list[str],
                 max_modal_frac: float = 0.5, min_distinct: int = 3) -> list[str]:
    """Pool-degenerate and majority-tied columns (Caliper deadness rules)."""
    dead = []
    for c in columns:
        v = pool[c].to_numpy(dtype=float)
        v = v[np.isfinite(v)]
        if v.size < 3 or np.unique(v).size < min_distinct:
            dead.append(c)
            continue
        vals, counts = np.unique(v, return_counts=True)
        if counts.max() / v.size >= max_modal_frac:
            dead.append(c)
    return dead


def smoothed_profiles(pool: pd.DataFrame, columns: list[str],
                      scales: pd.Series, smooth_frac: float = 0.10,
                      target_values: pd.Series | None = None):
    """Kernel-smoothed pool percentile profiles u_i(s) in (0, 1).

    u_i(s) = mean_p sigmoid((v_i(s) - v_i(p)) / h_i),  h_i = smooth_frac * s_i.
    Exactly affine-invariant, order-preserving, smooth in value space (the audited
    fix for hard-rank tie fragility under quantized features).
    Returns (profiles for pool rows, profile for target if given).
    """
    V = pool[columns].to_numpy(dtype=float)  # n x f
    h = (smooth_frac * scales.loc[columns]).to_numpy(dtype=float)  # f
    h_safe = np.where(h > 0, h, 1.0)

    def prof(vals: np.ndarray) -> np.ndarray:
        # vals: f -> out: f (clipped sigmoid, NaN-aware mean so that a NaN pool
        # value never poisons the profile; per-feature NaNs are charged upstream)
        z = np.clip((vals[None, :] - V) / h_safe[None, :], -60.0, 60.0)
        with np.errstate(invalid="ignore"):
            sig = 1.0 / (1.0 + np.exp(-z))
        return np.nanmean(sig, axis=0)

    U = np.vstack([prof(V[k]) for k in range(V.shape[0])])
    ut = prof(target_values[columns].to_numpy(dtype=float)) if target_values is not None else None
    return U, ut


def chance_constants(U: np.ndarray) -> np.ndarray:
    """Measured per-feature chance constant: mean over distinct pool pairs of (u_a - u_b)^2.
    Analytic anchor for continuous evidence: c0(n) = (n+1)/(6n). NaN-aware."""
    n, f = U.shape
    iu = np.triu_indices(n, k=1)
    D = U[iu[0]] - U[iu[1]]  # pairs x f
    with np.errstate(invalid="ignore"):
        c0 = np.nanmean(np.where(np.isfinite(D), D ** 2, np.nan), axis=0)
    return np.where(np.isfinite(c0), c0, 1e-9)


def ledoit_wolf(X: np.ndarray) -> tuple[np.ndarray, float]:
    """Ledoit-Wolf shrinkage covariance Sigma = (1-l) S + l * tr(S)/p * I.
    Returns (Sigma, lambda). Standard well-conditioned estimator for n ~ p.
    """
    X = np.asarray(X, dtype=float)
    n, p = X.shape
    if n < 3:
        return np.eye(p), 1.0
    Xc = X - X.mean(axis=0, keepdims=True)
    S = (Xc.T @ Xc) / max(n - 1, 1)
    mu = float(np.trace(S)) / p
    # delta^2 = ||S - mu I||_F^2 / p ; beta^2 = (1/n^2) sum_k ||x_k x_k' - S||_F^2 / p
    delta2 = float(((S - mu * np.eye(p)) ** 2).sum() / p)
    beta2 = 0.0
    for k in range(n):
        xk = Xc[k][:, None]
        beta2 += float((((xk @ xk.T) - S) ** 2).sum() / p)
    beta2 = beta2 / (n ** 2)
    beta2 = min(beta2, delta2)
    lam = 0.0 if delta2 == 0 else float(beta2 / delta2)
    Sigma = (1 - lam) * S + lam * mu * np.eye(p)
    return Sigma, lam


def mahalanobis_median_null(X: np.ndarray) -> tuple[np.ndarray, float]:
    """Return (Sigma^-1, m_P) with m_P the median Mahalanobis distance over pool pairs."""
    Sigma, _ = ledoit_wolf(X)
    try:
        P = np.linalg.pinv(Sigma, hermitian=True)
    except np.linalg.LinAlgError:
        P = np.eye(Sigma.shape[0])
    n = X.shape[0]
    iu = np.triu_indices(n, k=1)
    diffs = X[iu[0]] - X[iu[1]]
    d2 = np.einsum("ij,jk,ik->i", diffs, P, diffs)
    m = float(np.sqrt(np.median(d2))) if d2.size else 1.0
    if not np.isfinite(m) or m <= 0:
        m = 1.0
    return P, m


class PoolNull:
    """Pool-empirical null for a distance column: monotone PCHIP CDF within support,
    Generalized-Pareto tail beyond the q95 threshold (Peaks-over-Threshold).
    Keeps order and non-saturation for cross-planet pairs beyond pool support.
    """

    def __init__(self, pool_pair_distances: np.ndarray):
        d = np.asarray(pool_pair_distances, dtype=float)
        d = d[np.isfinite(d)]
        self.d = np.sort(d)
        self.n = self.d.size
        self.q95 = float(np.quantile(self.d, 0.95)) if self.n else 0.0
        # mid-rank empirical CDF evaluated at support points
        F = (np.arange(1, self.n + 1) - 0.5) / max(self.n, 1)
        uniq_d, idx = np.unique(self.d, return_index=True)
        self._pchip = PchipInterpolator(uniq_d, F[idx], extrapolate=False)
        # GPD fit on exceedances; xi floored at 0 (exponential tail) because
        # cross-body distances are unbounded: a bounded (xi<0) tail would saturate
        # exactly where cross-planet pairs live, defeating the null's purpose.
        exc = self.d[self.d > self.q95] - self.q95
        if exc.size >= 5:
            xi, _, sigma = stats.genpareto.fit(exc, floc=0.0)
            if not np.isfinite(xi) or xi < 0 or not np.isfinite(sigma) or sigma <= 0:
                xi, sigma = 0.0, max(float(np.mean(exc)), 1e-9)
        else:
            xi, sigma = 0.0, max(float(np.std(self.d)) if self.n else 1.0, 1e-9)
        self.xi, self.sigma = float(xi), float(sigma)
        self._F_at_q95 = float(self._eval_cdf(self.q95))

    def _eval_cdf(self, x: float) -> float:
        try:
            v = float(self._pchip(x))
            if np.isfinite(v):
                return min(max(v, 0.0), 1.0)
        except Exception:
            pass
        # fall back to empirical interpolation
        return float(np.searchsorted(self.d, x, side="right") / max(self.n, 1))

    def u(self, d: float) -> float:
        """Calibrated evidence in [0, 1): small d -> small u (unusually close)."""
        if not np.isfinite(d):
            return 1.0
        if d <= self.q95:
            return self._eval_cdf(d)
        y = d - self.q95
        if abs(self.xi) < 1e-8:
            tail = 1.0 - np.exp(-y / max(self.sigma, 1e-9))
        else:
            tail = 1.0 - (1.0 + self.xi * y / max(self.sigma, 1e-9)) ** (-1.0 / self.xi)
        tail = min(max(tail, 0.0), 1.0)
        return min(1.0 - (1.0 - self._F_at_q95) * (1.0 - tail), 1.0 - 1e-9)

    def u_batch(self, d: np.ndarray) -> np.ndarray:
        return np.array([self.u(x) for x in np.asarray(d, dtype=float)])


def fisher_combine(u_values: list[float]) -> float:
    """Fisher-style combination Y = -2 * sum ln(u); pooled pairs give its null."""
    u = np.clip(np.asarray(u_values, dtype=float), 1e-6, 1.0)
    return float(-2.0 * np.log(u).sum())


def wasserstein1(a: np.ndarray, b: np.ndarray, support: np.ndarray | None = None) -> float:
    """Exact 1-D Wasserstein distance between two discrete distributions
    (Vallender left-Riemann convention: W1 = sum_i |F_a(x_i) - F_b(x_i)| * delta).
    Exact for cell-mass histograms; consistent across all pairs."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    sa, sb = a.sum(), b.sum()
    if sa <= 0 or sb <= 0:
        return float("nan")
    a = a / sa
    b = b / sb
    if support is None:
        support = np.arange(len(a), dtype=float)
    ca = np.cumsum(a)
    cb = np.cumsum(b)
    # cell width from the support grid (uniform; the corpus histograms are uniform)
    dx = float(np.mean(np.diff(support))) if len(support) > 1 else 1.0
    return float(np.sum(np.abs(ca - cb)) * dx)


def jensen_shannon(p: np.ndarray, q: np.ndarray, base_ln2: bool = True) -> float:
    """Jensen-Shannon divergence (not sqrt; caller squares as needed)."""
    p = np.asarray(p, dtype=float)
    q = np.asarray(q, dtype=float)
    ps, qs = p.sum(), q.sum()
    if ps <= 0 or qs <= 0:
        return float("nan")
    p = p / ps
    q = q / qs
    m = 0.5 * (p + q)

    def kl(a, b):
        mask = a > 0
        return float(np.sum(a[mask] * np.log(a[mask] / np.where(b[mask] > 0, b[mask], 1e-12))))

    jsd = 0.5 * kl(p, m) + 0.5 * kl(q, m)
    return jsd / np.log(2.0) if base_ln2 else jsd


def spearman_redundancy(A: np.ndarray, B: np.ndarray) -> float:
    """Median |Spearman| between two distance columns over pool pairs."""
    if len(A) < 8 or len(B) < 8:
        return 0.0
    r = stats.spearmanr(A, B).statistic
    return float(abs(r)) if np.isfinite(r) else 0.0

def profile_for_target(pool: pd.DataFrame, columns, scales: pd.Series,
                       smooth_frac: float = 0.10,
                       target_values: pd.Series | None = None) -> np.ndarray:
    """Kernel-smoothed percentile profile of a single (out-of-pool) target row.

    Computationally identical to the ``ut`` returned by :func:`smoothed_profiles`
    (same formula, bandwidth, clipping and NaN-aware mean) but without rebuilding the
    target-independent pool profile matrix U — which d_profile used to recompute for
    EVERY (target, candidate) pair. Pure redundant-work elimination; equivalence is
    contract-tested (tests/test_profile_equivalence.py).
    """
    V = pool[columns].to_numpy(dtype=float)  # n x f
    h = (smooth_frac * scales.loc[columns]).to_numpy(dtype=float)  # f
    h_safe = np.where(h > 0, h, 1.0)
    vals = target_values[columns].to_numpy(dtype=float)
    z = np.clip((vals[None, :] - V) / h_safe[None, :], -60.0, 60.0)
    with np.errstate(invalid="ignore"):
        sig = 1.0 / (1.0 + np.exp(-z))
    return np.nanmean(sig, axis=0)
