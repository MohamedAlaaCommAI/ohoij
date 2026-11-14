# MERIDIAN — Mathematical Model (v1.0.0)

**MERIDIAN** = **M**ulti-**E**vidence **R**ank**I**ng with **D**omain-**I**ntegrated **A**greement **N**avigation.
A unified cross-planetary analog-discovery engine; the meridian connects the poles of a planet —
MERIDIAN connects Earth to the Moon and Mars.

## 1. Formal problem
Given a planetary target T (body b_T ∈ {Moon, Mars}) and an Earth pool P = {p_1..p_60}:
produce (i) a ranking of P by measurable physical similarity with uncertainty; (ii) per-pair
explanations; (iii) a resolution statement; (iv) an agreement statement across method arms;
(v) decision products on the similarity × suitability plane.

## 2. Evidence channels (each inherited from one audited lineage member)
- **C1 Regime (PRISM heritage)**: slope-class composition p_T (16-bin histogram, normalized);
  d_C1 = sqrt(JSD(p_T, p_C)/ln2) — information geometry on the probability simplex.
- **C2 Profile (CALIPER heritage)**: kernel-smoothed percentile profiles
  u_i(s) = mean_p σ((v_i(s)−v_i(p))/h_i), h_i = 0.10·s_i; measured chance constants
  c0_i = mean_{a<b}(u_i(a)−u_i(b))²; d_C2² = [Σ_{admitted} (u_i(T)−u_i(C))²/c0_i + charge] / |admitted|.
  Pairwise admission (three-valued semantics): admissible+finite → compared; admissible+NaN →
  charged at chance; inadmissible (wavelength/datum cross-body) → excluded from numerator AND denominator.
- **C3 Whitened process (CALIPER/CAPER)**: Ledoit-Wolf covariance Σ̂ on the 16-parameter
  datum-free process block; d_C3² = ΔᵀΣ̂⁻¹Δ / m_P² with m_P the median pool-pair Mahalanobis;
  pool-0.5/99.5-percentile z-clipping guard (lineage clips z-scores too; C7v3 at ±50σ).
- **C4 Distribution (CAPER/ORCA)**: exact 1-D Wasserstein (Vallender convention) on slope
  histograms and elevation-shape quantiles, each calibrated by its pool null
  (PCHIP CDF within support, GPD tail with ξ ≥ 0 beyond q95); d_C4 = RMS chance-unit composite.
- **C5 Gated proxies (SAGE)**: Moon→Earth maficity percentile geometry (Kaguya MI rank ↔
  Sentinel-2 iron-oxide rank), weight-capped at 0.5; crater/age domains defined Moon↔Mars only.

## 3. Chance calibration and fusion
Each channel d_c is divided by its pool RMS chance level μ_c (measured on Earth-Earth pairs),
so **D_c = 1 means "exactly as different as a random terrestrial pair"** — one unified null.
Weights are measured complementarity: w_c ∝ 1 − median|Spearman(channel distance columns)|.
Per-pair reliability ρ_c = cov · sqrt(vf_T·vf_C) · exp(−|ln(posting_T/posting_C)|/ln 16), floored 0.02,
dimmed by exp(−excluded/16) when inadmissible content was excluded.
**D²(T,C) = Σ_c w_c ρ_c D_c² / Σ_c w_c ρ_c**; score **S = 100·exp(−D)**; chance line **S_chance = 100/e ≈ 36.8**.

## 4. Uncertainty (deterministic + Bayesian)
- Delete-1 pool jackknife posterior: rebuild ALL pool state on P−{p}, re-rank, per candidate
  P(rank=1), mean rank, 90% interval. No RNG, byte-reproducible.
- Bayesian bootstrap (Rubin 1981), B=200, Dirichlet(1,…,1) emphasis, per-draw tilt.
- Feature-block jackknife stability γ = exp(−σ_D).

## 5. Agreement Navigator (consensus)
Three arms: **full** (MERIDIAN fusion), **typicality** (null-calibrated Fisher view),
**terrain_minimal** (lineage-faithful robust-scale RMS with P=3). Consensus = agreement-weighted
Borda over top-K=10 lists; arm agreement measured as Jaccard@10 (full-list τ is a diagnostic —
null-calibrated geometries compress mid-range differences, documented in CALIPER/CAPER).

## 6. Decision plane (similarity × suitability, never mixed)
Similarity axis: S. Suitability axis: H = 0.4·h_slope + 0.3·h_rough + 0.2·h_relief + 0.1·h_ice
(P90 slope vs 10°, 1500 m roughness vs 3 m, relief vs 1200 m, Moon ice favorability bonus).
Quadrants vs the chance line: strong_analog_favorable / strong_analog_hazardous / weak_analog_*.
Pareto frontier of (S, H) reported per target.

## 7. Global screening (Stage 7)
Copernicus GLO-30 via Microsoft Planetary Computer STAC (SAS-token signed COG reads); the same
core feature schema is computed on any 12-km Earth window at native posting; screened candidates
join the pool under the identical feature contract. Candidate list: 31 physiographically
stratified novel sites (hyperarid, polar, volcanic, tectonic, high-altitude classes).

## 8. Complexity
O(P·n_pairs) per channel; full ranking 0.31 s; consensus 1.3 s; 135×135 matrix ≈ 23 s;
jackknife posterior ≈ 48 s per target (60 full state rebuilds).
