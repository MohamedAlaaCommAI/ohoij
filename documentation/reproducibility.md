# Reproducibility Guide

This document explains how to reproduce the actual scientific results of AnalogAtlas from a
clean environment. The step-by-step install/run guide is [`../HOW_TO_RUN.md`](../HOW_TO_RUN.md);
this page focuses on reproduction fidelity: what is deterministic, what is seeded, what is
expected to differ slightly, and what has known constraints.

## 1. Environment

| Component | Version used for the shipped results | Notes |
|---|---|---|
| Python | 3.11+ (verified on 3.12) | numpy ≥ 1.26, pandas ≥ 2.1, scipy ≥ 1.11, scikit-learn ≥ 1.3, pytest ≥ 7.4 |
| Node.js | 20+ / npm 10 | React 18, Vite 5; only needed for the frontend |
| OS | Linux / macOS / Windows | nothing platform-specific |
| Hardware | single CPU core, no GPU, no network | network only for `npm install` and the optional Stage-7 screening provider |
| Disk | ~200 MB | node_modules ~150 MB dominate |

The shipped-results environment summary is `evidence/reproducibility/environment.json`.

## 2. Determinism contract

- The core geometry (channels C1–C4) and the delete-1 jackknife contain **no RNG**. Reruns
  are byte-reproducible apart from float formatting.
- The only stochastic element is the Bayesian bootstrap (B = 200), seeded
  `SEED = 20261114` in `meridian/meridian/config.py`.
- Feature extraction has no RNG (fixed seeds, deterministic rebinning).
- A rerun reproduces every shipped number to the stated precision; JSON structures are
  identical.

## 3. Reproduce the test suite (≈ 5 s)

```bash
cd meridian
python -m pytest tests -q
# expected: 22 passed (17 mathematical contract + 4 packaging portability + 1 equivalence)
```

The packaging tests simulate a fresh extraction in a subprocess (tmp CWD, no
`MERIDIAN_DATA_ROOT`) to prove the packaged `data/` resolution is portable.

## 4. Reproduce the baseline results (~6 min, writes `meridian/runs/`)

```bash
cd meridian
python runners/run_experiments.py --out runs
```

Artifacts: `rankings_full_corpus.csv`, `consensus_summary.csv`, `ablation_study.csv`,
`robustness_noise.csv`, `robustness_blanking.csv`, `robustness_pool_resampling.csv`,
`robustness_summary.json`, `uncertainty_flagships.csv`, `ground_truth_reference_recovery.csv`,
`ground_truth_summary.json`, `mineral_proxy_ablation.csv`, `experiment_summary.json`,
`runtime_profile.json`.

Sanity anchors on a correct rerun (from the shipped artifacts and verified in the repository
build run of 2026-11-14):
- L018 (Mons Mouton) → E056 (Kilimanjaro) rank 1, jackknife mean rank 1.0;
- M001 (Jezero) → E007 (Haughton Crater) rank 1;
- noise robustness τ ≈ 0.993 / 0.987 / 0.960 at 2/5/10 % with zero top-1 flips;
- FeO link r ≈ 0.948, MAE ≈ 1.29 wt % (n = 6 rows in the shipped GT1 table).

## 5. Reproduce the expanded-pool results (~11 min)

```bash
cd meridian
python runners/run_expanded.py --out runs_expanded
```

Artifacts: `rankings_expanded.csv`, `consensus_expanded.csv`, `expansion_summary.json`,
`baseline_vs_expanded_overlap.csv` (87 targets × 529-site pool). Note: the expanded pool's
chance null and weights are recomputed on the pool, so expanded S values are **not**
absolutely comparable to baseline S values (the frontend states this).

## 6. Regenerate the frontend data module and figures

```bash
pip install matplotlib   # figures only
python pipelines/gen_frontend_data.py     # rebuilds frontend/src/data/meridianResults.ts
python pipelines/make_figures.py          # writes evidence/figures/*.png
cd frontend && npm install && npm run build
```

`gen_frontend_data.py` reads only repository artifacts (`meridian/data`,
`evidence/experiment_results`, `datasets/metadata`) — no external inputs.

## 7. Re-acquire original data (optional; provenance verification)

The Tier-1 release inventory and acquisition scripts are shipped:

```bash
python pipelines/enumerate_drive.py --folder-url "<shared-workspace-url>" --out manifest.json
python pipelines/download_drive.py --manifest manifest.json --out ./drive_raw --priority P1
```

Upstream mission data (DEM rasters, imagery) are **not** redistributed; acquisition channels,
domains and licences are in `references/DATA_PROVENANCE.csv` and the per-source reference
files. Stage-7 screening re-acquires Copernicus GLO-30 live via Planetary Computer with
no credentials (short-lived SAS tokens; honor rate limits).

## 8. Known constraints on reproduction

- The Stage-7 screening provider needs network access and honors Planetary Computer rate
  limits (retry with backoff on HTTP 429).
- Expanded-pool rows carry reduced feature support by design; expanded results reproduce but
  must be interpreted under the expanded null (see
  [`validation_and_results.md`](validation_and_results.md) §4).
- Figures/fonts: `make_figures.py` registers available system fonts and falls back
  gracefully; on hosts without the CJK font the plots still render with the default font.
- `frontend/dist/` is a build artifact; rebuild locally rather than trusting a stale copy.
- Windows/macOS path handling is covered by the packaging tests; no env vars are required.

## 9. What is NOT reproducible from this repository

- The four competition delivery PDFs (their generator scripts and covers reference the
  team's internal packaging pipeline; the equivalent scientific content is this
  documentation set).
- The original 1,217 Tier-1 release raw files (identifiers shipped; access controlled by
  the team's Drive workspace).
- The third-party-derived expanded-pool integration build itself (its provenance and
  per-dataset licences are documented; the build is not redistributed).
