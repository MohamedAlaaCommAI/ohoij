"""MERIDIAN — Multi-Evidence RankIng with Domain-Integrated Agreement Navigation.

A unified cross-planetary analog-discovery engine for the AnalogAtlas 135-site corpus,
built on the audited lineage (C7v3, RAMS-R, RAMS-R++, ORCA, PRISM, CALIPER, CAPER, SAGE)
and the NASA Space Apps 2026 challenge "Identify Earth Locations that Analog the
Permanent Moon Base Locations and Mars".

MERIDIAN fuses five evidence channels under one chance-calibrated geometry:
  C1 Regime        (PRISM heritage)  sqrt-JSD on slope-class composition
  C2 Profile       (CALIPER heritage) chance-normalized percentile profiles
  C3 Whitened      (CALIPER/CAPER)   Ledoit-Wolf Mahalanobis on the process block
  C4 Distribution  (CAPER/ORCA)      exact W1 + pool-empirical null with GPD tails
  C5 Gated proxies (SAGE heritage)   mineral/crater/age proxies behind scientific gates

Fusion is measured (complementarity alphas) x per-pair reliability, with chance-level
missing-evidence charging. Uncertainty ships as a deterministic delete-1 jackknife
posterior plus a Bayesian bootstrap. A three-arm consensus (Agreement Navigator) and a
similarity x suitability decision plane complete the decision products.
"""

__version__ = "1.0.0"

SEED = 20261114
