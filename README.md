# AnalogAtlas

**A reproducible planetary analog discovery platform that identifies and ranks terrestrial
environments resembling candidate permanent Moon base locations and Mars sites using
multi-domain scientific evidence.**

**NASA Space Apps Challenge 2026** · Challenge: *Identify Earth Locations that Analog the
Permanent Moon Base Locations and Mars* · Team deliverable: **AnalogAtlas — MERIDIAN engine v1.1**

---

AnalogAtlas ranks a measured 60-site Earth pool against **75 lunar and Martian candidate
sites** using five evidence channels behind one chance-calibrated null, quantifies ranking
uncertainty with a deterministic jackknife posterior, and separates *similarity* from
*operational suitability* — never mixing them into one number. A v1.1 expanded-pool mode
re-fits the unchanged engine on **529 Earth windows** (469 survey windows + 12
high-resolution Barker LOLA / MRO CTX targets) and ranks 87 targets. Every number in this
repository is traceable to a shipped, regenerable artifact — seed 20261114, no GPU, no
network required.

## What AnalogAtlas does

| Question | Answer | Where |
|---|---|---|
| Which Earth sites analog *Mons Mouton*? | E056 Kilimanjaro, rank 1 — jackknife mean rank 1.00, P(rank 1) = 1.00 across all 60 delete-1 folds | `evidence/experiment_results/baseline_run/uncertainty_flagships.csv` |
| Which Earth sites analog *Gale crater*? | E008 McMurdo Dry Valleys, rank 1 | `evidence/experiment_results/baseline_run/` |
| How stable is a ranking? | Noise robustness τ = 0.993 / 0.987 / 0.960 at 2/5/10 % feature noise, **zero top-1 flips** | `robustness_summary.json` |
| Can it recover known analogs? | 5 of 8 published-reference analogs in the top 5 (6 of 8 in the top 10), misses explained in the artifact | `ground_truth_summary.json` |
| Does the mineral proxy track real composition? | FeO link r = 0.948, MAE 1.29 wt % (n = 6 GT rows) | `ground_truth_summary.json` |
| What has *not* been validated? | Field campaigns, lava tubes/dust discrimination, cross-planet Moon–Mars ranking quality, suitability thresholds (heuristics) — stated, not buried | [`documentation/validation_and_results.md`](documentation/validation_and_results.md) |

> **Discrepancy note (verified, not copied):** an earlier narrative report claimed "7 of 8
> references in the top 5". The shipped artifact
> (`ground_truth_summary.json`) — and this repository's fresh re-run — states **5 of 8 top-5 /
> 6 of 8 top-10**. The artifact is authoritative; see
> [`FINAL_REPOSITORY_AUDIT.md`](FINAL_REPOSITORY_AUDIT.md).

## How MERIDIAN works (90 seconds)

```mermaid
flowchart LR
    subgraph L1["Layer 1 · feature contract"]
        A["12 km windows<br/>51 core + 66 supplementary + 12 contextual<br/>137 documented features"]
    end
    subgraph L2["Layer 2 · five evidence channels"]
        C1["C1 Regime<br/>slope composition (JSD)"]
        C2["C2 Profile<br/>chance-normalized percentile profiles"]
        C3["C3 Whitened process<br/>Ledoit-Wolf Mahalanobis"]
        C4["C4 Distribution<br/>exact Wasserstein + pool nulls"]
        C5["C5 Gated proxies<br/>ordinal mineral/age (capped)"]
    end
    subgraph L3["Layer 3 · chance-calibrated fusion"]
        F["pairwise admission (kappa=2)<br/>reliability rho<br/>D^2 = sum w*rho*D^2 / sum w*rho<br/>S = 100 exp(-D)"]
    end
    subgraph L4["Layer 4 · decision products"]
        U["jackknife posterior<br/>+ Bayesian bootstrap"]
        N["Agreement Navigator<br/>3-arm weighted Borda"]
        H["decision plane<br/>S x H, never fused"]
    end
    L1 --> L2 --> F --> L4
```

- **S = 100·exp(−D)** where D is the fused chance-calibrated distance; S ≈ 36.8 is the
  chance line. **S is a similarity score, never a probability.**
- **Comparability is pairwise**: wavelength-tagged features need λ ≥ 2·posting on both sides;
  datum-dependent features never cross bodies; the crater record is gated Moon↔Mars only.
- **Missing admissible evidence is charged at chance** — never zero, never imputed.
- **Three ranking arms** (full / typicality / terrain-minimal) and their measured
  disagreement are surfaced, not averaged away.
- Full mathematics: [`documentation/mathematical_model.md`](documentation/mathematical_model.md) ·
  methodology: [`documentation/scientific_methodology.md`](documentation/scientific_methodology.md) ·
  lineage and design laws: [`documentation/algorithm_description.md`](documentation/algorithm_description.md).

## Earth, Moon and Mars coverage

| Body | Baseline sites | Expanded additions | Primary mission sources |
|---|---|---|---|
| Earth | 60 measured 12-km windows | +469 survey windows (12 physiographic regions) | Copernicus GLO-30 (ESA), Sentinel-2, Landsat (NASA/USGS) |
| Moon | 35 candidates (incl. Mons Mouton, Malapert, Shackleton-class) | +8 high-resolution Barker LOLA 5 m south-polar targets | SLDEM2015/LOLA (NASA/JAXA), Kaguya MI (JAXA), Diviner (NASA) |
| Mars | 40 candidates (Jezero, Gale, Mawrth Vallis, Olympus Mons, …) | +4 MRO CTX controlled-DTM targets | MOLA MEGDR + MRO CTX DTMs (NASA/USGS), USGS geologic maps |

**Data provenance** is a first-class deliverable: [references/NASA_REFERENCES.md](references/NASA_REFERENCES.md)
(NASA sources only), [references/NON_NASA_REFERENCES.md](references/NON_NASA_REFERENCES.md)
(ESA / JAXA / USGS / others), and the field-level catalog
[references/DATA_PROVENANCE.csv](references/DATA_PROVENANCE.csv) (+ [.json](references/DATA_PROVENANCE.json))
— every dataset's provider, domain, licence, retrieval channel and verification status.

## Interactive frontend

The React + TypeScript app presents the **real executed MERIDIAN results** through a
10-stage scientific user journey (planet selection → explorer → ranking → uncertainty →
decision plane → portfolio → comparison → provenance). Screenshots in
[`frontend/docs/`](frontend/docs/). The adapter architecture makes the provenance policy
visible: the default adapter serves `REAL_MERIDIAN_OUTPUT`; `?mode=mock` switches to a
clearly labeled `MOCK_DEMONSTRATION` dataset — proof of the labeling, never the default.

```bash
cd frontend
npm install
npm run dev        # open the printed localhost URL
```

## Quick start

```bash
# engine tests (no network needed)
cd meridian
pip install -r ../requirements.txt
python -m pytest tests -q          # expect: 22 passed

# regenerate the baseline scientific artifacts (~6 min)
python runners/run_experiments.py --out runs

# v1.1 expanded-pool run (~11 min)
python runners/run_expanded.py --out runs_expanded

# frontend (needs npm install; works offline afterwards)
cd ../frontend && npm install && npm run dev
```

Full guide: [`HOW_TO_RUN.md`](HOW_TO_RUN.md) · reproduction fidelity:
[`documentation/reproducibility.md`](documentation/reproducibility.md).

## Deploying the demo (Vercel)

The repository ships `vercel.json`, so importing it into Vercel deploys the static demo
with zero configuration: Vercel runs the frontend production build and serves
`frontend/dist` (SPA rewrites included). `.vercelignore` keeps the engine tree, the
datasets and the root `requirements.txt` out of the deploy context, which prevents
Vercel's zero-config detection from mistaking the repository for a Python app (the
"Unable to find any Python entrypoints" build error) — there is no server component by
design; the site serves precomputed, hash-verified results while MERIDIAN stays an
offline CLI (see Quick start). The alternative manual setup — project settings,
Root Directory = `frontend` (Vercel then auto-detects Vite) — produces the same result
without `vercel.json`.

## Repository map

```
meridian/     MERIDIAN engine (Python): channels, taxonomy, fusion, consensus,
              uncertainty, suitability, screening + runners + 22 tests + packaged data/
frontend/     AnalogAtlas app (React 18 + TS + Vite 5), real-result adapter + labeled mock
pipelines/    data acquisition (Tier-1 release) + regeneration (frontend data, figures)
datasets/     data-release documentation layer: metadata, dictionaries, bundles, integrity
evidence/     executed results: baseline_run/, expanded_run/, figures/, reproducibility/
references/   NASA_REFERENCES.md · NON_NASA_REFERENCES.md · DATA_PROVENANCE.csv/.json
documentation/  architecture · methodology · mathematical model · algorithm · data flow ·
                validation · challenge alignment · reproducibility
.github/      CI: Python test suite + frontend build on every push/PR
```

Architecture details: [`documentation/architecture.md`](documentation/architecture.md).

## Key scientific results (seed 20261114, all regenerable)

- **Headline pair**: L018 Mons Mouton → E056 Kilimanjaro, rank 1, posterior mean rank 1.00,
  P(rank 1) = 1.00 across all 60 folds (delete-1 jackknife, deterministic).
- **Published-reference recovery**: 5 of 8 in the top 5, 6 of 8 in the top 10 (three pairs at
  rank 1: Gale→McMurdo, Jezero→Haughton, Taurus-Littrow→Ellesmere), the two misses explained
  in `ground_truth_summary.json`.
- **FeO measurement link**: r = 0.948, MAE 1.29 wt % (n = 6 GT rows).
- **Robustness**: noise τ 0.993 / 0.987 / 0.960 (2/5/10 %) with zero top-1 flips; blanking τ
  0.557 / 0.375 (10/30 %) — weaker, disclosed; pool-resampling median top-1 agreement 0.51 —
  mid-pack, disclosed.
- **Consensus honesty**: full-vs-typicality top-1 agreement 0.12 (the arms genuinely
  disagree; the Agreement Navigator surfaces it).
- **Expanded pool (v1.1)**: 87 targets × 529-site pool in ~633 s; recalibrated weights
  (distribution 0.583, profile 0.146, whitened 0.146, regime 0.125); baseline-vs-expanded
  agreement honestly LOW (top-1 0.161, top-10 Jaccard 0.173) — expected: the chance null
  moves with the pool and feature support is reduced; the frontend labels the two tables as
  not absolutely comparable.
- **22/22 automated tests** (17 contract + 4 packaging + 1 profile-equivalence).

## Scientific limitations (stated, not buried)

- S is pool-relative: scores change meaning if the pool changes (that is what
  chance-calibrated means).
- Mars comparisons are bounded by the 463 m MOLA posting (fine bands excluded pairwise);
  Kaguya MI mineralogy stops at ±50° latitude; the crater record is undefined on Earth.
- The typicality arm materially disagrees with the full arm (surfaced, not hidden).
- Expanded-pool rows carry reduced feature support (4 scalars + slope histogram); no C5
  proxies; no jackknife posteriors on the expanded pool.
- Suitability thresholds are engineering heuristics, not measurements.
- Not validated: field campaigns, lava-tube/dust discrimination, Moon–Mars cross-ranking
  quality. Details: [`documentation/validation_and_results.md`](documentation/validation_and_results.md).

## Scientific integrity commitments

- S = 100·exp(−D) is a similarity score, never a probability; similarity and suitability are
  never fused; missing evidence renders as MISSING, never as zero; body-gated evidence is
  excluded rather than imputed.
- Every data surface carries adapter provenance (`REAL_MERIDIAN_OUTPUT` vs
  `MOCK_DEMONSTRATION`).
- No fabricated sources, scores, or validation numbers; unverifiable references are labeled
  (`Portal verified` / `Unverified`) in the provenance catalog — including one DOI claimed in
  the source material that did **not** resolve and is explicitly not published.

## Documentation

| Document | Contents |
|---|---|
| [HOW_TO_RUN.md](HOW_TO_RUN.md) | install, run, test, reproduce from a fresh machine |
| [documentation/architecture.md](documentation/architecture.md) | repository layout, module map, data flow |
| [documentation/scientific_methodology.md](documentation/scientific_methodology.md) | the methodology as implemented |
| [documentation/mathematical_model.md](documentation/mathematical_model.md) | equation-level reference |
| [documentation/algorithm_description.md](documentation/algorithm_description.md) | lineage programs → MERIDIAN, feature tiers |
| [documentation/data_provenance.md](documentation/data_provenance.md) | the complete data flow + honesty section |
| [documentation/validation_and_results.md](documentation/validation_and_results.md) | tests, experiments, limitations |
| [documentation/challenge_alignment.md](documentation/challenge_alignment.md) | official challenge ↔ shipped mechanisms |
| [documentation/reproducibility.md](documentation/reproducibility.md) | determinism, seeds, rerun anchors |
| [FINAL_REPOSITORY_AUDIT.md](FINAL_REPOSITORY_AUDIT.md) | build audit: counts, test results, discrepancies |

## Installation

```bash
git clone <this repository>
cd AnalogAtlas
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd frontend && npm install && cd ..
```

Python 3.11+, Node.js 20+. No database, no backend, no GPU, no credentials.

## License and citation

- **Code**: MIT — see [LICENSE](LICENSE).
- **Data**: the repository's processed tables are project-generated; the underlying mission
  data remain under their upstream terms, documented per dataset in
  [references/DATA_PROVENANCE.csv](references/DATA_PROVENANCE.csv) (NASA PDS public domain,
  CC0 for the NASA/USGS ARD collections, JAXA DARTS terms, Copernicus open licence, USGS
  public-domain policy).

Cite as (see [CITATION.cff](CITATION.cff)):

```
AnalogAtlas Team (2026). AnalogAtlas: a reproducible planetary analog discovery platform
for candidate Moon base locations and Mars sites (MERIDIAN engine v1.1).
NASA Space Apps Challenge 2026.
```

## Acknowledgements

Built on open mission archives: NASA PDS (MOLA, LOLA, Diviner, TES, CTX), the NASA/USGS
Astrogeology ARD collections, JAXA DARTS (Kaguya MI, SLDEM2015), ESA Copernicus (GLO-30,
Sentinel-2), USGS Astrogeology (geologic maps, crater databases), NASA LP DAAC
(ECOSTRESS/VIIRS/EMIT), and the Microsoft Planetary Computer STAC platform. Full
attributions with verified links: [references/NASA_REFERENCES.md](references/NASA_REFERENCES.md) ·
[references/NON_NASA_REFERENCES.md](references/NON_NASA_REFERENCES.md).
