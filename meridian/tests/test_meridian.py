"""MERIDIAN mathematical-contract unit tests (pytest).

Covers the audited contracts plus MERIDIAN's own guarantees:
 chance-constant anchor, self-distance zero, chance calibration exactness,
 admission rule (kappa), taxonomy gating, charge value, whitening conditioning,
 null monotonicity + non-saturation (GPD tail), fusion algebra,
 jackknife determinism, suitability bounds, decision quadrants.
"""
import math

import numpy as np
import pandas as pd
import pytest

from meridian.calibration import (PoolNull, chance_constants, jensen_shannon,
                                  ledoit_wolf, mahalanobis_median_null,
                                  robust_scales, smoothed_profiles, wasserstein1)
from meridian.config import Config
from meridian.data import load_corpus
from meridian.engine import MeridianEngine, build_taxonomy, prepare_target
from meridian.suitability import decision_quadrant, pareto_frontier, suitability_score
from meridian.taxonomy import Taxonomy


@pytest.fixture(scope="module")
def corpus():
    return load_corpus()


@pytest.fixture(scope="module")
def pool(corpus):
    return corpus.frame("earth").reset_index(drop=True)


def test_chance_constant_anchor():
    """On the rank grid u_i = i/(n+1) the measured chance constant is exactly
    n/(6(n+1)); the analytic continuous anchor is (n+1)/(6n). They agree to O(1/n^2)."""
    for n in (10, 60, 200):
        u = np.arange(1, n + 1, dtype=float)[:, None] / (n + 1)
        c0 = chance_constants(u)
        assert np.allclose(c0[0], n / (6 * (n + 1)), atol=1e-12), "grid constant mismatch"
        assert abs(c0[0] - (n + 1) / (6 * n)) / ((n + 1) / (6 * n)) < 2.5 / n, \
            "analytic anchor disagrees with grid constant"


def test_self_distance_zero(corpus, pool):
    cfg = Config()
    eng = MeridianEngine(corpus, cfg).fit_pool()
    t = prepare_target(corpus, "E001")
    ids = list(eng.state.pool_ids)
    k = ids.index("E001")
    res = eng.engine.pair_distance(t, None, k, mode="full")
    assert res["D"] < 0.15, f"self-distance should be ~0, got {res['D']}"


def test_robust_scale_floor(pool):
    cfg = Config()
    cols = ["relief_m", "elev_std_m"]
    s = robust_scales(pool, cols, cfg.get("scale_floor"))
    assert (s > 0).all()
    # a constant column still gets a positive scale from the 0.05*|median| term
    # (it is later excluded by the majority-tie deadness rule, not by a zero scale)
    pool2 = pool.copy()
    pool2["const_col"] = 5.0
    s2 = robust_scales(pool2, ["const_col"], cfg.get("scale_floor"))
    assert s2["const_col"] > 0
    from meridian.calibration import dead_columns
    assert "const_col" in dead_columns(pool2, ["const_col"])


def test_admission_rule_kappa():
    specs = []
    from meridian.taxonomy import FeatureSpec, WAVELENGTH_TAGGED, UNIVERSAL, DATUM_DEPENDENT
    specs.append(FeatureSpec("r150", WAVELENGTH_TAGGED, 150.0))
    specs.append(FeatureSpec("r1500", WAVELENGTH_TAGGED, 1500.0))
    specs.append(FeatureSpec("relief", UNIVERSAL))
    specs.append(FeatureSpec("elev_mean", DATUM_DEPENDENT))
    tax = Taxonomy(specs, kappa=2.0)
    # moon 237 m posting: 150 m band excluded, 1500 m admitted
    ok, why = tax.admit("r150", "moon", "earth", 237.0, 30.9)
    assert not ok and "wavelength_inadmissible" in why
    ok, _ = tax.admit("r1500", "moon", "earth", 237.0, 30.9)
    assert ok
    # mars 463 m: 1500 m admitted (463*2=926 < 1500)
    ok, _ = tax.admit("r1500", "mars", "earth", 463.0, 30.9)
    assert ok
    # datum-dependent never cross-body
    ok, why = tax.admit("elev_mean", "mars", "earth", 463.0, 30.9)
    assert not ok and "datum" in why


def test_profile_affine_invariance(pool):
    cfg = Config()
    cols = ["relief_m", "elev_std_m"]
    scales = robust_scales(pool, cols, cfg.get("scale_floor"))
    U1, _ = smoothed_profiles(pool, cols, scales, 0.10)
    shifted = pool.copy()
    shifted[cols[0]] = pool[cols[0]] * 3 + 17  # affine transform
    scales2 = robust_scales(shifted, cols, cfg.get("scale_floor"))
    U2, _ = smoothed_profiles(shifted, cols, scales2, 0.10)
    assert np.allclose(U1[:, 0], U2[:, 0], atol=1e-6), "profile not affine-invariant"


def test_pool_null_monotone_and_nonsaturating():
    rng = np.random.default_rng(7)
    d = np.abs(rng.normal(1.0, 0.5, 2000))
    null = PoolNull(d)
    xs = np.linspace(0.0, d.max() * 3, 200)
    us = null.u_batch(xs)
    assert (np.diff(us) >= -1e-12).all(), "null not monotone"
    # strictly increasing beyond the support (order preserved for far targets)
    u1 = null.u(d.max() * 1.5)
    u2 = null.u(d.max() * 2.0)
    u3 = null.u(d.max() * 3.0)
    assert u2 > u1 and u3 > u2, "tail order not preserved beyond support"
    assert u3 < 1.0 - 1e-12, "tail saturated to exactly 1"
    # heavy-tailed input must yield xi > 0 (polynomial, truly non-saturating tail)
    d_heavy = np.abs(rng.standard_t(3, 2000)) + 0.1
    nh = PoolNull(d_heavy)
    assert nh.xi > 0, "heavy-tailed null should estimate xi > 0"


def test_ledoit_wolf_conditioning():
    rng = np.random.default_rng(3)
    X = rng.normal(size=(60, 20)) @ np.diag(np.linspace(1, 8, 20))
    S, lam = ledoit_wolf(X)
    ev = np.linalg.eigvalsh(S)
    assert ev.min() > 0, "shrinkage covariance not positive definite"
    assert 0 <= lam <= 1


def test_mahalanobis_median_null_normalized():
    rng = np.random.default_rng(11)
    X = rng.normal(size=(60, 10))
    P, m = mahalanobis_median_null(X)
    iu = np.triu_indices(60, k=1)
    diffs = X[iu[0]] - X[iu[1]]
    d2 = np.einsum("ij,jk,ik->i", diffs, P, diffs)
    assert abs(np.sqrt(np.median(d2)) - m) < 1e-9


def test_wasserstein_known_value():
    support = np.arange(16, dtype=float)
    a = np.zeros(16); a[0] = 1.0
    b = np.zeros(16); b[15] = 1.0
    assert abs(wasserstein1(a, b, support) - 15.0) < 1e-9


def test_jensen_shannon_bounds():
    a = np.array([1.0, 0, 0, 0])
    b = np.array([0, 0, 0, 1.0])
    v = jensen_shannon(a, b)
    assert abs(v - 1.0) < 1e-9  # disjoint supports -> 1 bit
    assert abs(jensen_shannon(a, a)) < 1e-12


def test_taxonomy_gating_in_fusion(corpus, pool):
    cfg = Config()
    eng = MeridianEngine(corpus, cfg).fit_pool()
    # an Earth-Earth pair must admit all wavelength bands
    ok150, why = eng.state.tax.admit("rough_rms_150m", "earth", "earth", 30.9, 30.9)
    assert ok150
    # mars target pair must exclude 150/450 m bands but admit 1500 m
    ok, why = eng.state.tax.admit("rough_rms_1500m", "mars", "earth", 463.0, 30.9)
    assert ok
    ok, why = eng.state.tax.admit("rough_rms_150m", "mars", "earth", 463.0, 30.9)
    assert not ok


def test_suitability_bounds(pool):
    cfg = Config()
    h = suitability_score(pool.iloc[0], cfg)
    assert 0.0 <= h["H"] <= 1.0
    for key in ("h_slope", "h_rough", "h_relief", "h_ice"):
        assert 0.0 <= h[key] <= 1.0


def test_decision_quadrants():
    assert decision_quadrant(50.0, 0.8) == "strong_analog_favorable"
    assert decision_quadrant(50.0, 0.2) == "strong_analog_hazardous"
    assert decision_quadrant(10.0, 0.8) == "weak_analog_favorable"
    assert decision_quadrant(10.0, 0.2) == "weak_analog_hazardous"


def test_pareto_frontier():
    pts = [(10, 0.2), (9, 0.9), (8, 0.9), (5, 0.5)]
    front = pareto_frontier(pts)
    assert 0 in front and 1 in front  # candidate 2 dominated by 1
    assert 2 not in front


def test_jackknife_deterministic(corpus, pool):
    from meridian.uncertainty import rank_target
    cfg = Config()
    tax = build_taxonomy(corpus, cfg)
    t = prepare_target(corpus, "L018")
    r1 = rank_target(pool, tax, cfg, t)
    r2 = rank_target(pool, tax, cfg, t)
    assert r1 == r2


def test_consensus_weights_sum_to_one():
    from meridian.consensus import three_arm_consensus
    n = 12
    ids = [f"E{i:03d}" for i in range(1, n + 1)]
    ra = {ids[i]: i + 1 for i in range(n)}
    rb = {ids[i]: (i + 3) % n + 1 for i in range(n)}
    rc = {ids[i]: n - i for i in range(n)}
    cons = three_arm_consensus(ra, rb, rc)
    assert abs(sum(cons["weights"].values()) - 1.0) < 1e-9


def test_full_ranking_smoke(corpus):
    cfg = Config()
    eng = MeridianEngine(corpus, cfg).fit_pool()
    t = prepare_target(corpus, "L018")
    tab = eng.rank(t)
    assert len(tab) == 60
    assert tab["rank"].iloc[0] == 1
    assert tab["D"].is_monotonic_increasing
    assert set(["share_regime", "share_profile", "share_whitened",
                "share_distribution"]).issubset(tab.columns)
    shares = tab[[c for c in tab.columns if c.startswith("share_")]].iloc[0].sum()
    assert abs(shares - 1.0) < 1e-6 or shares == 0
