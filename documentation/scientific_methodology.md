# MERIDIAN — Scientific Methodology

MERIDIAN (**M**ulti-**E**vidence **R**ank**I**ng with **D**omain-**I**ntegrated **A**greement
**N**avigation) is the algorithmic core of AnalogAtlas. It ranks a measured Earth pool
against lunar and Martian candidate sites using five evidence channels behind one
chance-calibrated null, quantifies uncertainty deterministically, and surfaces — rather than
averages away — disagreement between method families. This document describes the actual
implementation; the equation-level reference is
[`mathematical_model.md`](mathematical_model.md) and the module map is
[`architecture.md`](architecture.md).

## 1. The scientific problem

The 2026 Space Apps challenge asks: *which Earth locations genuinely analog candidate
permanent lunar base sites and Mars sites?* Answering with data, not aesthetics, requires
comparing physical evidence across three bodies whose measurements differ in posting,
coverage, datum and definition. MERIDIAN's design laws follow from that problem:

1. Every channel distance is divided by its own **measured chance level**, so "D = 1" has the
   same meaning everywhere: *exactly as different as a random terrestrial pair*.
2. Comparability is decided **pairwise**, not globally: wavelength-tagged and
   datum-dependent features can be comparable for one pair and inadmissible for another.
3. Body-gated evidence (crater record, geologic ages) is **excluded from numerator and
   denominator** for pairs where it is scientifically undefined — never imputed, never
   treated as zero.
4. Missing admissible evidence is **charged at the chance expectation** (the pair is no more
   similar than random for that feature), keeping scores honest under partial coverage.
5. Method disagreement is **surfaced** through a three-arm consensus, not hidden by
   averaging into one number.
6. Similarity (S) and operational suitability (H) are **never fused** into one score.

## 2. Input data and feature representation

Input is the shipped feature contract over 135 sites (60 Earth pool, 35 lunar, 40 Martian
candidates), 12 km × 12 km windows each, in `meridian/data/final_datasets/`:

- **Core matrix (135 × 137)** — 51 core features (44 full three-body availability),
  66 supplementary, 12 contextual, gated/QA rows; every column documented in
  `datasets/dictionaries/feature_dictionary.csv`.
- **Supplementary matrix** — texture (GLCM/LBP/Gabor/edge), PSD bands, wavelet energies,
  quantile and variogram extensions.
- **Domain catalogs** — lunar mineralogy (Kaguya MI), Mars geologic ages (USGS), crater
  density (Robbins), Earth spectral indices (Sentinel-2), Earth thermal (Landsat), Moon ice
  favorability (LOLA/Diviner).
- **Ground truth** — FeO table, elevation anchors, same-recipe checks, curated published
  analog cases.

Provenance for all inputs: [`data_provenance.md`](data_provenance.md).

## 3. Normalization and harmonization

- Units standardized (meters, degrees, bits, dimensionless indices, ordinal ranks).
- **Robust scale floor** per feature: `s_i = max(IQR, 0.05·std, 0.05·|median|, 10⁻³·max|v|,
  10⁻⁹)` — insensitive to outliers, never zero (`calibration.robust_scales`).
- **Kernel-smoothed percentile profiles**: `u_i(s) = mean_p σ((v_i(s) − v_i(p))/h_i)` with
  `h_i = 0.10·s_i` — exactly affine-invariant, order-preserving, and smooth in value space
  (the audited fix for hard-rank tie fragility under quantized features).
- **Robust z-clipping** at the pool's 0.5/99.5 percentiles for the process block, so a
  single heavy-tailed site cannot dominate covariance geometry (the guard is load-bearing:
  removing it materially shifts rankings).

## 4. Comparability taxonomy

`taxonomy.py` enforces six code-enforced classes and pairwise admission:

| Class | Meaning | Admission rule |
|---|---|---|
| UNIVERSAL | datum-free shape/integral statistics | always admissible |
| WAVELENGTH_TAGGED | carries a physical wavelength λ | admissible iff λ ≥ κ·max(posting_T, posting_C), κ=2 |
| DATUM_DEPENDENT | absolute-elevation statistics | never cross-body |
| DISTRIBUTION | histograms / quantile shapes | always admissible |
| BODY_GATED | maficity, cratering, age | defined only on listed body pairs |
| CONTEXT | thermal, ice, land cover | never fused |

Three-valued admission semantics in the profile channel: admissible+finite → compared;
admissible+NaN → charged at chance; inadmissible → excluded from **both** numerator and
denominator (incomparable, not missing). The channel is dimmed by `exp(−excluded/16)` when
inadmissible content was excluded, because the comparison is less complete.

## 5. The five evidence channels

| Channel | Heritage | What it measures | Distance |
|---|---|---|---|
| C1 Regime | PRISM | slope-class composition (16-bin histogram) | √Jensen–Shannon divergence |
| C2 Profile | CALIPER | 51-feature percentile profiles with measured per-feature chance constants | chance-normalized mean squared difference over admitted features |
| C3 Whitened process | CALIPER/CAPER | 16-parameter datum-free process block under Ledoit–Wolf covariance | ΔᵀΣ̂⁻¹Δ / m_P² (m_P = median pool-pair Mahalanobis) |
| C4 Distribution | CAPER/ORCA | slope histogram + elevation-shape quantiles | exact 1-D Wasserstein (Vallender), pool-null calibrated (PCHIP CDF + GPD tails, ξ ≥ 0) |
| C5 Gated proxies | SAGE | Moon↔Earth maficity percentile geometry; crater/age Moon↔Mars | within-table percentile difference; weight-capped at 0.5; defined only when both lookups succeed |

Pool state (scales, profiles, chance constants, covariance, nulls) is computed on the Earth
pool and **frozen before any target is scored** — the leakage contract inherited from the
audited lineage and enforced by construction (`MeridianEngine.fit_pool`).

## 6. Fusion, calibration and the score

Per pair, each channel distance is divided by its pool RMS chance level μ_c (measured on
Earth–Earth pairs), giving D_c = 1 at "random terrestrial pair" difference. Per-pair
reliability ρ_c = coverage · √(vf_T·vf_C) · exp(−|ln(posting ratio)|/ln 16), floored at 0.02
and dimmed by exclusions. Weights w_c are **measured complementarity**: 1 − median |Spearman|
between channel distance columns over pool pairs, normalized — never hand-set.

```
D²(T,C) = Σ_c w_c ρ_c D_c² / Σ_c w_c ρ_c          S = 100·exp(−D)
```

S = 100·e⁻¹ ≈ 36.8 is the chance line. **S is a similarity score, never a probability.**
The C5 proxy distance converts percentiles to chance units via E|r₁−r₂| = 1/3 for
independent percentiles, and enters with its cap.

## 7. Consensus — the Agreement Navigator

Three arms rank every target: **full** (5-channel fusion), **typicality** (null-calibrated
Fisher evidence view, Y = −2·Σ ln u), **terrain_minimal** (lineage-faithful robust-scale RMS
with inherited P=3 charge). Consensus is an agreement-weighted Borda count over top-10
lists, where arm agreement is the Jaccard@10 overlap (full-list τ is diagnostic only —
null-calibrated geometries compress mid-range differences). The consensus exists to expose
disagreement: on this corpus, full-vs-typicality top-1 agreement is 0.12 and mean τ is
0.19, and the frontend renders the arms side by side rather than hiding them.

## 8. Uncertainty estimation

- **Delete-1 pool jackknife posterior** (deterministic, no RNG): rebuild **all** pool state
  on P−{p} for each of 60 members, re-rank all candidates, and report per-candidate mean
  rank, P(rank=1), and 90% rank interval. This is the honest, audited choice — no
  approximation shortcuts.
- **Bayesian bootstrap** (Rubin 1981), B=200, Dirichlet(1,…,1) emphasis with a bounded
  per-draw tilt; the only stochastic element, seeded at 20261114.
- **Feature-block stability** γ = exp(−σ_D) from delete-1 feature-block jackknife on the
  top-1.

## 9. Suitability analysis and the decision plane

H = 0.4·h_slope + 0.3·h_rough + 0.2·h_relief + 0.1·h_ice (P90 slope vs 10°, 1500 m roughness
vs 3 m, relief vs 1200 m, Moon ice favorability bonus). H is computed per candidate and
presented on a separate decision-plane axis against S with the chance line; quadrants are
strong/weak analog × favorable/hazardous. A Pareto frontier of (S, H) is computed per
target. The separation is a program contract: suitability never enters the fused distance.

## 10. Output interpretation

- `rankings_full_corpus.csv`: per-target per-candidate rank, D, S, channel shares, H,
  quadrant, arm ranks, consensus score.
- `uncertainty_flagships.csv`: jackknife posterior per flagship candidate.
- `expanded_run/`: the 529-site pool rerun (87 targets) with recalibrated pool state —
  a genuine engine run, not a score transplant. Expanded-pool S values are **not** absolutely
  comparable to baseline S values (different chance null); the frontend states this.
- Frontend surfaces carry adapter provenance (`REAL_MERIDIAN_OUTPUT` vs
  `MOCK_DEMONSTRATION`); `?mode=mock` is a clearly labeled demonstration mode.

## 11. Mathematical assumptions and known limitations

- The unified null is **pool-relative**: S values change meaning if the pool changes (by
  design — that is what "chance-calibrated" means; it is not an absolute similarity).
- The chance constants assume exchangeability of pool pairs; a strongly clustered pool
  would move μ_c.
- GPD tails with ξ ≥ 0 keep cross-planet distances unsaturated, at the cost of
  conservative tail evidence.
- The typicality arm materially disagrees with the full arm — surfaced, not resolved.
- The mineral-proxy channel is explanatory only (0/35 top-1 changes when ablated); claims
  about it are downgraded accordingly in the validation report.
- Mars evidence is bounded by MOLA posting; lunar mineralogy stops at ±50° latitude; the
  crater record does not exist on Earth.
- Expanded-pool rows carry reduced feature support (four scalars + histogram); no C5
  proxies; no jackknife posteriors (529 folds not shipped).
- Full validation numbers, including what has **not** been validated, are in
  [`validation_and_results.md`](validation_and_results.md).
