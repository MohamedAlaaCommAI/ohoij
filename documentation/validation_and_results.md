# Validation and Results

Every number below comes from a shipped, regenerable artifact (seed 20261114). The
repository build re-executed the complete baseline suite and verified that all scientific
values match the shipped artifacts exactly (only wall-clock runtime differs between
machines); see [`../FINAL_REPOSITORY_AUDIT.md`](../FINAL_REPOSITORY_AUDIT.md).

## 1. Test suite — 22 passed

`meridian/tests/` (pytest, **22 passed, 0 failed** — verified in the repository build,
2026-11-14, `evidence/reproducibility/pytest_output.txt`):

- **17 mathematical contract tests** — verify equations against analytic cases, not against
  themselves: the Wasserstein implementation reproduces the exact Vallender result on a
  two-point-mass case; the Jensen–Shannon regime channel returns zero self-distance and full
  distance on disjoint distributions; Ledoit–Wolf whitening recovers identity scaling on
  standardized pools; the taxonomy admits/charges/excludes exactly as documented
  (three-valued semantics, including the numerator-and-denominator exclusion rule); the
  jackknife posterior is deterministic; the Agreement Navigator's Borda aggregation reduces
  to plain Borda when arm agreements are equal; suitability bounds and quadrant logic;
  Pareto frontier; robust scale floor; chance-constant analytic anchor.
- **4 packaging portability tests** — the engine resolves its packaged `data/` directory
  from any working directory with no environment variables (fresh-extraction subprocess
  test; expanded-corpus load; slope-histogram rebin stays a proper distribution).
- **1 profile-equivalence test** — the fast target-profile path is bitwise-equivalent to the
  reference computation (a pure redundant-work elimination from the expanded-pool run).

## 2. Code-vs-equation audit — six defects found and fixed (pre-release)

The two critical ones: (1) the distribution channel's Fisher-type mapping treated "unusually
close" as a large distance — the full-fusion C4 channel now uses raw W1 chance-unit
distances, with typicality evidence confined to the typicality arm; (2) the typicality arm
never ranked — it read the full-arm distance (NaN for that arm) and silently fell back to
pool order. The remaining four: the comparability taxonomy was not applied inside the
profile channel (now admission is profile-wide with three-valued semantics); GPD tail
saturation under negative shape (ξ now floored at 0 with refit); the Wasserstein
discretization lost a half-bin at boundaries (now exact Vallender); NaN/heavy-tail
propagation (features excluded from the whitened block when missing, z-clipped at pool
0.5/99.5 percentiles). Leakage checks passed: pool state is frozen before targets are
scored, perturbations touch only the target row, and the jackknife rebuilds state per fold.

## 3. Flagship results (executed full-corpus run)

The full-corpus run (seed 20261114) ranked all 75 planetary targets against the 60-site
Earth pool. Four flagship targets carry full deterministic posteriors
(`evidence/experiment_results/baseline_run/uncertainty_flagships.csv`):

| Target | Rank 1 analog (full arm) | Posterior mean rank | P(rank=1) | 90% rank CI |
|---|---|---|---|---|
| L018 Mons Mouton | E056 Kilimanjaro | 1.00 | 1.000 | [1, 1] |
| M001 Jezero (CTX-refined) | E007 Haughton Crater (rank 1, consistent with the CALIPER reference) | 1.00 | 1.000 | [1, 1] |
| L022 Malapert Massif | E007 Haughton Crater | 1.00 | 1.000 | [1, 1] |
| M002 Gale Crater | E008 McMurdo Dry Valleys (rank 1, matches the CAPER reference) | 1.02 | 0.983 | [1, 1] |

(Runtime differs by hardware: 100.6 s in the shipped run, 55.1 s in the repository build
rerun; all ranking values identical.)

### 3.1 Published-reference recovery

Eight curated analog references with published pedigree anchor the corpus. Per the shipped
artifact `ground_truth_summary.json` (verified identically in the repository rerun):

| Pair | Rank | In top 5 | In top 10 |
|---|---|---|---|
| L018 → E056 Kilimanjaro (program consensus) | 1 | ✓ | ✓ |
| L022 → E007 Haughton (published exploration analog) | 1 | ✓ | ✓ |
| M002 → E008 McMurdo (reference rank 1) | 1 | ✓ | ✓ |
| M001 → E007 Haughton (reference rank 1) | 1 | ✓ | ✓ |
| L001 → E049 Ellesmere (reference rank 1) | 1 | ✓ | ✓ |
| L002 → E007 Haughton (cratered mare geometry) | 6 | ✗ | ✓ |
| M001 → E002 Atacama (reference rank 1) | 13 | ✗ | ✗ |
| M015 → E009 massif (reference top-1) | 26 | ✗ | ✗ |

**Totals: 5 of 8 in the top 5, 6 of 8 in the top 10.**

> **Discrepancy note.** An earlier narrative report ("Final Scientific Validation Report")
> claimed "7 of 8 in the top 5". The shipped artifact — and the repository rerun — state
> 5/8 top-5 and 6/8 top-10. The artifact is authoritative; the discrepancy is recorded in
> [`../FINAL_REPOSITORY_AUDIT.md`](../FINAL_REPOSITORY_AUDIT.md). The one full miss
> (M001→E002 Atacama at rank 13) and the M015 case ship with the artifact, unhidden.

### 3.2 FeO measurement link

The engineered lunar maficity ranks (Kaguya MI percentile geometry) are validated against
independently compiled Kaguya FeO weight-percent measurements in the shipped GT1 table:
Pearson **r = 0.948**, **MAE = 1.29 wt %**, **n = 6 rows** (bias +1.08 wt %).

> **Discrepancy note.** The narrative report says "over the 35 lunar sites"; the shipped
> GT1 table has **n = 6** rows. The artifact is authoritative and the number is quoted as
> n = 6 throughout this repository.

## 4. Expanded-pool validation (v1.1)

Integration evidence (all shipped): (a) definition audit — four scalars map exactly
(relief P98−P2, Horn 3×3 slope median and P90, 150 m moving-mean roughness RMS); the
hypsometric integral does not and is excluded; (b) empirical cross-calibration on the shared
Copernicus GLO-30 source — identical Death Valley window agrees to 0.02% in relief; nine
near-neighbour named-site pairs (within 60 km) show median relative deltas 5.7% (relief),
12.5% (slope median), 9.8% (slope P90); the 62.3% 150 m roughness delta is the expected
placement sensitivity of a wavelength-tagged feature; (c) rebin integrity contract-tested
(unit mass, non-negativity; mass above 45° preserved as QA, max 15.2%); (d) schema purity —
the engine's feature set is byte-identical to v1.0; (e) admission semantics — expanded rows
carry NaN for the 47 non-shared core features, charged at the chance distance.

Executed expanded run (shipped artifact; rerunnable ~11 min): 87 targets × 529-site pool.
Recalibrated fusion weights (measured, never hand-set): distribution 0.583, profile 0.146,
whitened 0.146, regime 0.125 — the distribution channel dominates because it is the only one
with complete evidence for every expanded row. **Baseline-vs-expanded agreement is honestly
LOW**: top-1 agreement 0.161 and top-10 Jaccard 0.173 across the 75 shared targets
(`baseline_vs_expanded_overlap.csv`) — expected, since the chance null and weights move with
the pool and feature support is reduced; the frontend labels the two tables as not
absolutely comparable.

**What is NOT validated for the expanded pool** (stated plainly): the delete-1 jackknife
posterior is a baseline-pool capability (529 folds not shipped); C5 gated proxies do not
operate on expanded rows (EMIT classes not calibrated to Kaguya maficity); expanded S values
are not absolutely comparable to baseline S values; expanded-pool rows inherit
survey-grid coordinate provenance (shipped per-window in `expanded_window_metadata.csv`).

## 5. Robustness battery (ten flagship targets)

| Family | Result | Reading |
|---|---|---|
| Feature noise 2/5/10 % | τ 0.993 / 0.987 / 0.960; **zero top-1 flips at every level** | strongest robustness result in the audited lineage |
| Blanking 10/30 % | τ 0.557 / 0.375 | exercises the charge semantics; weaker than noise, disclosed |
| Pool resampling (60 draws) | median top-1 agreement 0.51 | mid-pack; genuine method sensitivity that the Agreement Navigator exists to surface |

## 6. Ablations and sensitivity

- **Leave-one-channel-out** on ten flagships (`ablation_study.csv`): every channel is
  ablatable; rankings quantify each channel's contribution.
- **Mineral-proxy ablation**: 0 of 35 lunar top-1 selections change, mean τ = 1.0 — the
  channel is weight-capped and ordinal; its honest role is domain coverage and per-pair
  explanation, and claims are downgraded accordingly.
- **κ=0 ablation** (no wavelength admission) produces measurable shifts — confirming the
  admission rule bites (it was a no-op before the audit fixed the profile-channel taxonomy).
- **Parameter sensitivity**: weight-cap 0.5 on C5 invariant in [0.4, 0.7]; bandwidth
  h = 0.10·s preserves top-3 order on flagships within 0.075–0.15; the z-clip guard is
  load-bearing; the GPD ξ ≥ 0 floor affects ~23% of feature nulls.

## 7. Runtime profile

Full ranking with three arms and consensus 1.34 s per target (shipped run); single-arm
ranking 0.36 s; consensus 1.54 s; full 135 × 135 matrix ≈ 26.7 s; jackknife posterior ≈ 38 s
per target (60 full state rebuilds) in the repository build. Complexity O(P·n_pairs) per
channel; fusion linear in channels. Expanded pool: 7.3 s per target.

## 8. What has NOT been validated (stated plainly)

- Field validation against new in-situ campaigns.
- Lava-tube and dust-dynamics discrimination (no corpus-scale inventories exist).
- Cross-planet Moon–Mars ranking quality against independent references (the corpus has
  none).
- The suitability thresholds remain engineering heuristics with cited basis, not
  measurements.
- ORCA-family decision products remain report-based (no executable artifact shipped in the
  lineage).
