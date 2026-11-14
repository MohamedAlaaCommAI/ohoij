# HOW TO RUN ANALOGATLAS — Complete Installation and Execution Guide

This guide lets a new developer run the entire project from a fresh machine without asking
anyone anything. AnalogAtlas has three runnable parts: (1) the **MERIDIAN engine** (Python),
(2) the **test suite**, and (3) the **AnalogAtlas frontend** (React + TypeScript). There is
**no database and no backend server** by design: the executed engine output is served to the
frontend through a swappable data-adapter layer (see Architecture below). Environment used
for the shipped results: Python 3.11+, Node.js 20+ / npm 10+, no GPU, no network needed
except for `npm install` and the optional Stage-7 screening provider.

---

## QUICK START (60 seconds)

```bash
# 1. Frontend (interactive demo of the real results)
cd frontend
npm install
npm run dev          # open the printed localhost URL

# 2. Engine tests (22 tests: 17 contract + 4 packaging + 1 profile-equivalence)
cd ../meridian
pip install -r ../requirements.txt
python -m pytest tests/ -q     # expect: 22 passed
```

---

## 1. Project architecture (what runs where)

```
AnalogAtlas/
├── frontend/            React + TS + Vite app (static build; no backend required)
│   └── src/services/    apiAdapter interface → realAdapter (baked-in REAL results)
│                        or mockAdapter (?mode=mock, clearly labeled)
├── meridian/            Python engine source (5 evidence channels, fusion, consensus)
│   └── data/            PACKAGED datasets — found from any CWD, no env vars needed
│       ├── final_datasets/   core/supplementary/master matrices, registry, expanded corpus
│       ├── catalogs/         the 9 release catalogs + site feature catalog + corrected stats
│       ├── ground_truth/     FeO/elevation/same-recipe tables + reference cases
│       ├── expanded/         expanded-pool metadata: window QA, calibration, context, summary
│       └── baseline_runs/    shipped baseline rankings (for overlap comparison)
├── runners (meridian/runners/)   run_experiments.py (baseline) + run_expanded.py (v1.1 pool)
├── tests (meridian/tests/)       22 pytest tests
├── pipelines/           data acquisition + regeneration scripts
├── documentation/       8 scientific/technical documents
├── datasets/            data-release documentation layer (metadata, dictionaries, bundles)
├── evidence/            executed results (baseline_run/, expanded_run/, figures/, repro)
├── references/          NASA / non-NASA references + DATA_PROVENANCE.csv/.json
└── requirements.txt     Python dependencies
```

**v1.1 expanded-pool mode**: the expanded run re-fits the UNCHANGED engine on the 529-site
pool (60 baseline sites + 469 expanded survey windows; 12 additional high-resolution Barker
LOLA / MRO CTX targets ship inside `meridian/data/`):

```bash
cd meridian
python runners/run_expanded.py --out runs_expanded
# -> rankings_expanded.csv, consensus_expanded.csv, expansion_summary.json,
#    baseline_vs_expanded_overlap.csv   (~11 min; 87 targets x 529-site pool)
```

The frontend's Ranking page shows the expanded-pool top-10 for every target with a
recalibration/non-comparability notice; the Explorer lists the expanded windows and targets.

**Data flow**: mission catalogs → `pipelines` → `meridian/data` (packaged, shipped) →
`runners/run_experiments.py` (baseline) / `runners/run_expanded.py` (v1.1) →
rankings/posteriors/consensus JSON+CSV → `pipelines/gen_frontend_data.py` →
`frontend/src/data/meridianResults.ts` → `npm run build` → static site. The frontend never
hardcodes scientific values; when a live API exists, implement `HttpApiAdapter` (endpoints
documented in `frontend/src/services/apiAdapter.ts`) and flip one line in
`adapterContext.tsx`.

## 2. Requirements

| Component | Version | Notes |
|---|---|---|
| Python | 3.11 or newer | numpy, pandas, scipy, scikit-learn, pytest |
| Node.js | 20 or newer | npm 10; React 18, Vite 5 |
| Disk | ~200 MB | repository ~25 MB, node_modules ~150 MB |
| OS | Linux / macOS / Windows | nothing platform-specific |

## 3. Engine execution (regenerate every scientific artifact)

```bash
cd meridian
pip install -r ../requirements.txt

# 3.1 Contract tests (should print: 22 passed)
python -m pytest tests -q

# 3.2 Full-corpus experiment suite (~1–2 min; writes runs/)
python runners/run_experiments.py --out runs

# 3.3 Expanded-pool run (v1.1; ~11 min; writes runs_expanded/)
python runners/run_expanded.py --out runs_expanded
# Expected artifacts: rankings_expanded.csv, consensus_expanded.csv,
# expansion_summary.json, baseline_vs_expanded_overlap.csv
```

Determinism: the core geometry and the delete-1 jackknife contain **no RNG**; the Bayesian
bootstrap is seeded (`SEED = 20261114` in `meridian/meridian/config.py`). A rerun reproduces
every shipped number byte-for-byte (float formatting aside) — verified in the repository
build; see `evidence/reproducibility/pytest_output.txt` and
[`documentation/reproducibility.md`](documentation/reproducibility.md) for the rerun anchors.

## 4. Frontend execution

```bash
cd frontend
npm install            # once
npm run dev            # dev server with hot reload
npm run build          # production build -> dist/ (fully static; host anywhere)
npm run preview        # serve the production build locally
```

Demonstration mode: the header button "Demo data" (or `?mode=mock` in the URL) switches the
adapter to the clearly-labeled MOCK dataset — proof of the provenance-labeling policy. The
default adapter serves the **real executed MERIDIAN output**.

## 5. Dashboard interpretation (what the screens mean)

- **S score** = 100·exp(−D) where D is the fused chance-calibrated distance. S = 36.8 is the
  chance line (a random terrestrial pair); higher = more similar. **Not a probability.**
- **H index** = operational suitability (slope 0.4 / roughness 0.3 / relief 0.2 / ice 0.1),
  rendered on a separate axis, never fused into S.
- **Quadrants** (strong/weak analog × favorable/hazardous) combine S vs chance line and H ≥/＜ 0.5.
- **Posterior columns** come from the deterministic delete-1 jackknife: P(rank 1), mean rank,
  90% rank interval across all 60 pool-state rebuilds.
- **MISSING badges** mean the evidence is genuinely unavailable (not zero, not imputed).
- **Arm ranks / consensus**: full vs typicality vs terrain-minimal arms and the Borda consensus.

## 6. Reproducing the figures and documents

```bash
pip install matplotlib
python pipelines/make_figures.py                 # result figures -> evidence/figures/
python pipelines/gen_frontend_data.py            # regenerate frontend data module
```

The feature dictionary regenerates via `pipelines/update_feature_dictionary.py`.

## 7. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `pytest: command not found` | venv not active | `python -m venv .venv && source .venv/bin/activate` then `pip install -r requirements.txt` |
| `npm install` fails on font JS | registry hiccup | retry; the app has no other native deps |
| Frontend shows MOCK banner | `?mode=mock` in URL or toggle pressed | remove query param / click toggle |
| Ranking page empty | adapter returned no ranking for that target | Earth-pool sites have no cross-body ranking by design — pick a Moon/Mars target |
| `core_feature_matrix.csv not found ... searched roots: ...` | data/ removed from the project | restore `meridian/data/` from the repository or set `MERIDIAN_DATA_ROOT` |
| Expanded panel missing on Ranking page | expanded run not executed in this tree | run `python runners/run_expanded.py --out runs_expanded` then `python pipelines/gen_frontend_data.py && npm run build` |
| Run artifacts differ slightly | float formatting | numbers match to stated precision; JSON structure identical |
| Planetary Computer STAC 429 | rate limit on screening | retry with backoff; only affects Stage-7 beyond-pool search |

## 8. Known limitations

Mars comparisons are bounded by the 463 m MOLA posting (fine bands excluded pairwise); Kaguya
MI mineralogy stops at ±50° latitude; the typicality arm disagrees materially with the full
arm (surfaced, not hidden); ORCA remains report-based; no database/backend exists because the
shipped architecture serves executed results statically (a documented, swappable adapter
covers the future API). v1.1 expanded-pool specifics: reduced feature support on expanded rows
(four scalars + slope distribution; everything else charged at the chance distance), no C5
proxies, no delete-1 posteriors, and expanded-pool S values are NOT absolutely comparable to
baseline S values (different chance null). See
[`documentation/validation_and_results.md`](documentation/validation_and_results.md) for the
full list.

## 9. Deploying the demo site (Vercel)

The repository includes `vercel.json` (root): Vercel runs `cd frontend && npm ci && npm run
build` and serves `frontend/dist` with SPA rewrites — no other project settings are needed.
Import the repository in the Vercel dashboard (or run `npx vercel` from the repo root) and
the deploy completes without manual configuration. `.vercelignore` excludes the engine
tree, datasets and the root `requirements.txt` from the deploy context; this is deliberate —
without it, Vercel's zero-config detection sees `requirements.txt`, classifies the project
as a Python app and fails with "Unable to find any Python entrypoints" (it looks for
`app.py` / `api/*.py` exporting `app`, which this project does not have). The architecture
is static by design (§8): the site serves executed, hash-verified results, and MERIDIAN
itself is an offline CLI that does not run on Vercel. To preview the production build
locally instead: `cd frontend/dist && python3 -m http.server 8080`, or `npm run preview`
inside `frontend/`.
