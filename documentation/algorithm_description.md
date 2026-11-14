# Algorithm Description — from the Five Lineage Programs to MERIDIAN

## 1. From challenge to method

The 2026 Space Apps challenge (*Identify Earth Locations that Analog the Permanent Moon Base
Locations and Mars*) demands a systematic, data-driven comparison of geological,
topographical, environmental and subsurface features across Earth, the Moon and Mars —
beyond visual similarity and beyond the handful of famous analog sites. AnalogAtlas answers
with MERIDIAN: a chance-calibrated, multi-domain evidence engine over a measured 60-site
Earth pool and 75 lunar/Martian targets, plus a v1.1 expanded-pool mode over 529 Earth
windows and 87 targets.

## 2. The five lineage approaches and what they taught us

MERIDIAN was built after auditing five earlier algorithm programs from the project lineage.
Each contributes one evidence channel and one measured lesson:

| Approach | Core idea | Measured contribution | Documented weakness |
|---|---|---|---|
| PRISM | Information geometry: slope-regime compositions compared by Jensen–Shannon distance; ordinal maficity proxy validated against Kaguya FeO (r = 0.948, MAE 1.29 wt%) | The regime channel; FeO measurement link; composition-space thinking | Composition only; no terrain-magnitude evidence; ordinal proxies fused uncritically |
| CALIPER | Chance-normalized percentile profiles; measured per-feature chance constants; κ=2 wavelength admission | The profile channel; the chance-calibration concept; comparability taxonomy | Null-calibrated geometry compresses mid-range differences; single-view rankings fragile |
| CAPER | Ledoit–Wolf whitened process block; exact Wasserstein distribution distances with pool-empirical nulls and GPD tails | The whitened and distribution channels; robustness discipline | Fixed weights by hand; sensitive to heavy-tailed z-scores without clipping |
| ORCA (report-based) | Decision-layer thinking: uncertainty, portfolio selection, explanation-first outputs | Agreement Navigator concept; portfolio and explanation products | No dataset shipped; could not be executed end-to-end |
| SAGE | Gated ordinal proxies (mineral, crater, geologic age); body-aware comparability gates | The gated-proxy channel; BODY_GATED taxonomy class | Gate rules informal; needed formalization into three-valued semantics |

Cross-cutting findings, each measured during the lineage audits, became MERIDIAN's design
laws: every channel distance must be divided by its own measured chance level (one unified
null); wavelength-tagged and datum-dependent features must be admitted pairwise, never
globally; body-gated evidence must be excluded from numerator AND denominator, never
imputed; heavy-tailed scores need clipping guards; method disagreement must be surfaced, not
averaged away; and similarity must never be mixed with suitability.

## 3. Unified architecture and the feature-contract tiers

The pipeline has six layers. Layer 0 is mission data and harmonization (see
[data_provenance.md](data_provenance.md)). Layer 1 is the common feature contract over
12-km windows, stated in explicit tiers: the core contract is **51** CORE_SIMILARITY
features (37 UNIVERSAL, 6 WAVELENGTH_TAGGED, 4 SUPPORT_DEPENDENT, 4 DATUM_DEPENDENT), of
which 44 have full three-body availability and 7 have documented partial availability. The
dictionary additionally documents **66** SUPPLEMENTARY features (texture, PSD-band, wavelet,
quantile and variogram extensions in the supplementary matrix), **12** CONTEXTUAL
dossier-only streams (thermal, ice, mineralogy and geology context — never fused), **2**
GATED + 2 SUPPLEMENTARY_GATED body-restricted proxies, and **4** QA_METADATA columns —
**137 documented features in total**, each labeled with its contract tier and covering every
shipped matrix column. (This resolves the stale "46-feature" count from earlier drafts.)

Layer 2 computes the five evidence channels. Layer 3 chance-calibrates and fuses them.
Layer 4 produces the decision products: three ranking arms, the Agreement Navigator
consensus, deterministic posteriors, the similarity-by-suitability decision plane, and
portfolio selection with per-pair explanations. Layer 5 is delivery: the AnalogAtlas
frontend and the shipped artifacts.

## 4. Expanded-pool operation (v1.1)

Version 1.1 adds an expanded-pool operating mode without touching any equation: the MERIDIAN
engine is re-fit with the pool state — scales, percentile profiles, chance constants,
whitening covariance, complementarity weights — recomputed on an expanded Earth pool of 529
sites (the 60 baseline sites plus 469 candidate survey windows integrated from a
third-party-derived build whose primary sources are Copernicus GLO-30 12-km extractions on a
30 m grid — the same source, window size and posting convention as the baseline pool). Its
five terrain features were audited definition-by-definition against our dictionary: four map
exactly (relief as P98−P2, Horn 3×3 slope median and P90, 150 m moving-mean roughness RMS);
its hypsometric integral does NOT (dimensionless vs our datum-referenced midpoint) and is
excluded. The source's 90×1° slope histogram is weighted-rebinned onto our 16×2.8125°
[0,45°) scheme with mass above 45° preserved as a QA column (maximum observed 15.2%). Every
other core feature stays NaN for expanded rows, and MERIDIAN's three-valued admission
charges it at the chance distance — no imputation, no new math. The 12 high-resolution
planetary targets (8 Barker LOLA 5 m south-polar DTMs; 4 MRO CTX controlled DTMs — NASA/USGS
sources, see [references/NASA_REFERENCES.md](../references/NASA_REFERENCES.md)) are added as
targets on the same terms.

Integration validation: (a) definition audit of every mapped field; (b) empirical
cross-calibration on the shared GLO-30 source — the identical Death Valley window agrees to
0.02% in relief, and nine near-neighbour named-site pairs (within 60 km) show median
relative deltas of 5.7% (relief), 12.5% (slope median) and 9.8% (slope P90); the 150 m
roughness delta of 62.3% is the expected placement sensitivity of a wavelength-tagged
feature; (c) rebin integrity contract-tested (unit mass, non-negativity); (d) schema purity
— the engine's feature set is byte-identical to v1.0; (e) admission semantics — expanded
rows carry NaN for the 47 non-shared core features, charged at the chance distance.

## 5. Decision products

- **Rankings with uncertainty**: full-arm rankings per target plus delete-1 jackknife
  posteriors (mean rank, P(rank=1), 90% interval) for flagship targets.
- **Agreement statement**: pairwise τ and top-K overlap between arms, consensus rank.
- **Decision plane**: similarity S vs the chance line, suitability H, quadrants, Pareto
  frontier — never fused.
- **Portfolio selection**: primary anchor + regime/mineral/low-hazard complements with
  redundancy notes derived from measured channel shares.
- **Per-pair explanations**: channel distances, shares, admissibility notes, most-similar
  and most-different features (top-8 each).
- **Stage-7 screening**: beyond-pool search over Copernicus GLO-30 via Planetary Computer
  under the identical feature contract.

## 6. Validation summary

22 automated contract/packaging/equivalence tests (analytic-case verification, not
self-comparisons); an equation-by-equation audit that found and fixed six defects before the
shipped results; robustness battery (noise τ 0.993/0.987/0.960 at 2/5/10% with zero top-1
flips; blanking τ 0.557/0.375; pool-resampling median top-1 agreement 0.51); ground-truth
battery (published-reference recovery per the shipped artifact: 5 of 8 in the top 5, 6 of 8
in the top 10, with the two misses explained in the artifact; FeO link r = 0.948, MAE
1.29 wt%, n = 6). Full details and the exact shipped-artifact numbers:
[validation_and_results.md](validation_and_results.md).
