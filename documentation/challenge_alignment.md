# Challenge Alignment — Official Requirements and the Five Evaluation Dimensions

**Challenge (official):** *Identify Earth Locations that Analog the Permanent Moon Base
Locations and Mars* — NASA Space Apps Challenge 2026,
https://www.spaceappschallenge.org/2026/challenges/permanent-moon-base-locations-and-mars/

> Sourcing note: the official challenge page blocks automated fetching from the project's
> build environment (HTTP 403 via Cloudflare). The challenge statement below was
> reconstructed from search-index snippets of the official page, the official local-organizer
> post quoting the challenge in full (NASA Space Apps Faisalabad, LinkedIn), and the lineage
> program reports quoting the statement as fetched on 2026-11-13/14. All sources agree.
> No official judging weights were published beyond the five criteria; anything beyond them
> is labeled as project strategy, not official requirements.

## 1. Official challenge objectives → shipped mechanisms

| # | Official requirement | MERIDIAN mechanism | Where |
|---|---|---|---|
| R1 | Search Earth for environments mimicking candidate **lunar** base locations | Rank 75 planetary targets (35 lunar + 8 high-resolution south-polar) against the Earth pool; ranked analogs with scores + jackknife uncertainty | `runners/run_experiments.py` E1; `evidence/experiment_results/baseline_run/` |
| R2 | Same for **Mars** sites | 40 Mars targets (Jezero, Gale, Mawrth Vallis, Olympus Mons, …) + 4 CTX-DTM expanded targets; Mars-specific gating (463 m posting → bands < 926 m excluded pairwise) | same, Mars rows |
| R3 | Compare geological, topographical, environmental and **subsurface** features systematically | Five-domain evidence fusion with explicit comparability (terrain, mineralogy, crater record, geologic ages; ice favorability as suitability); ablations quantify each domain's contribution | `fusion.py`, `taxonomy.py`; `ablation_study.csv` |
| R4 | Go **beyond visual similarity**: geology and processes | Distribution-level and process-level evidence (slope-regime compositions, PSD, variograms, whitened process block), not images | `channels.py` C1/C3/C4 |
| R5 | Account for **extreme temperatures, lava tubes, ice deposits, dust** as discriminating factors | Suitability streams (thermal LST, ice favorability, hazard proxies) kept deliberately separate from similarity — always reported beside it, never silently mixed | `suitability.py`; catalogs 08/09; environment context |
| R6 | Go **beyond the familiar** polar and desert analogs: find unstudied extreme locations | Stage-7 global screening over Copernicus GLO-30 (Planetary Computer STAC) computing the identical feature schema on any 12-km window; v1.1 expanded pool adds 469 survey windows across 12 physiographic regions | `screening.py`; expanded-pool run |
| R7 | Use **open NASA and partner data** | Every dataset traced: NASA vs external sources in separate reference files, verified URLs, licences, retrieval channels | `references/` |

## 2. The five evaluation dimensions

| Dimension | How AnalogAtlas addresses it |
|---|---|
| **Impact** | Concrete users named: Artemis-era site planning, crew training site selection, science traverse planning, terrestrial extreme-environment research. Analog maps with uncertainty make analog-site choice defensible instead of anecdotal. |
| **Creativity** | A genuinely new algorithmic core (not a re-implementation): measured chance calibration across heterogeneous bodies, three-valued admission semantics, measured (not asserted) channel weights, agreement-weighted consensus, similarity/suitability separation, and an expanded-pool mode that re-fits the unchanged engine on 529 sites. |
| **Validity** | 22 contract/packaging/equivalence tests verified against analytic cases; a six-defect equation-by-equation audit fixed before the shipped results; robustness battery with shipped artifacts; ground-truth anchors (published-reference recovery, FeO measurement link); every number traceable to a shipped, regenerable artifact; honest limitation sections everywhere. |
| **Relevance** | Directly answers the challenge for both bodies (lunar base candidates AND Mars sites), with the official "beyond familiar sites" consideration answered by global screening + the expanded pool. |
| **Presentation** | A 10-stage interactive scientific journey (React + TypeScript) showing only executed engine results with provenance labels, a documented mock mode, screenshots in `frontend/docs/`, and this documentation set. |

## 3. What the five lineage programs left open (the innovation space)

1. Suitability was never fused or delivered as a decision product anywhere in the lineage —
   MERIDIAN ships the decision plane (similarity × suitability) without mixing them.
2. No two-stage global search existed — all five ranked within a fixed 60-site pool; the
   challenge asks to *search Earth*. Stage-7 screening + the 529-site expanded pool answer this.
3. No subsurface evidence — proxies (ice-deposit favorability) are shipped as context and
   documented as such; no corpus-scale subsurface inventories exist (stated limitation).
4. No Moon–Mars joint decision layer — the crater/age domains are gated Moon↔Mars and the
   taxonomy documents exactly which comparisons are defined.
5. Inconsistent flagship behavior across engines — the Agreement Navigator surfaces
   agreement/disagreement instead of hiding it.

## 4. Judging-oriented commitments (risk register)

- **Validity:** cross-body scores are never presented as probabilities; S = 100·exp(−D) is a
  similarity score and the chance line S ≈ 36.8 carries pool-relative semantics.
- **Relevance:** every mathematical component carries a one-line physical reading in the docs.
- **Presentation:** the frontend is self-explanatory (maps + top-K tables + decision plane),
  and all figures/artifacts are regenerable.
- **Impact:** named users and concrete decisions the products support.
