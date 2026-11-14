# FINAL REPOSITORY AUDIT

**AnalogAtlas — MERIDIAN · GitHub repository build audit**
Generated 2026-11-14 by the repository build process. All counts are **measured** from the
final tree (scripts in the build toolchain: `build_repo.py`, `gen_provenance.py`,
`collect_audit_stats.py`, `gen_integrity_report.py`), not estimated.

---

## 1. Final repository structure

| Path | Files | Contents |
|---|---|---|
| root | 9 | `README.md`, `HOW_TO_RUN.md`, `FINAL_REPOSITORY_AUDIT.md`, `CITATION.cff`, `LICENSE`, `requirements.txt`, `.gitignore`, `vercel.json`, `.vercelignore` |
| `meridian/` | 50 | MERIDIAN engine (12 modules), 2 runners, 22-test suite, packaged `data/` (29 files, 1.94 MB) |
| `frontend/` | 34 | React 18 + TS + Vite 5 app, screenshots, `dist/` production build (untracked; rebuilt by CI/local) |
| `pipelines/` | 8 | acquisition (`enumerate_drive`, `download_*`), regeneration (`gen_frontend_data`, `make_figures`, `update_feature_dictionary`), architecture diagram |
| `datasets/` | 21 | data-release documentation layer: metadata (4), dictionaries (2), release bundles (13), SHA-256 integrity report, README |
| `evidence/` | 24 | `experiment_results/baseline_run/` (12), `experiment_results/expanded_run/` (4), `figures/` (5), `reproducibility/` (2), `environment.json` |
| `references/` | 4 | `NASA_REFERENCES.md`, `NON_NASA_REFERENCES.md`, `DATA_PROVENANCE.csv`, `DATA_PROVENANCE.json` |
| `documentation/` | 8 | architecture, methodology, mathematical model, algorithm, data provenance, validation, challenge alignment, reproducibility |
| `.github/` | 1 | CI workflow (`tests.yml`: Python suite + frontend build) |

**Total: 159 tracked files, 13.51 MB** (excluding `node_modules/`, `frontend/dist/`, local run
outputs `meridian/runs*/`, and the TypeScript build info — all covered by `.gitignore`). Source code: 3,631 lines of
Python (engine + pipelines), 1,891 lines of TypeScript/TSX.

## 2. Dataset inventory summary

- **Engine-consumed packaged data** (`meridian/data/`): 29 files, 1.94 MB —
  6 final matrices (incl. the 616-row expanded corpus), 11 catalogs, 6 ground-truth tables,
  5 expanded-pool metadata tables, 1 baseline-run rankings artifact.
- **Data-release documentation layer** (`datasets/`): 70 data files checksummed in
  `DATA_INTEGRITY_REPORT.md` (SHA-256, 10.85 MB total across `meridian/data`, `datasets`,
  `evidence`), plus 13 Tier-1 release bundles and 4 metadata tables.
- **Duplicate resolution** (vs the source package): `expanded_features_12km.csv` was
  byte-identical to `master_site_feature_matrix.csv` → master shipped once;
  `evidence/{expansion_summary.json, consensus_expanded.csv, baseline_vs_expanded_overlap.csv}`
  were byte-identical to the `expanded_run/` copies → shipped once;
  `rankings_full_corpus.csv` ships once (engine path). Nothing excluded silently — every
  removed file is named here or in `datasets/DATA_INTEGRITY_REPORT.md`.

## 3. Provenance catalog (`references/DATA_PROVENANCE.csv` / `.json`)

- **46 dataset rows**; 35 physically included, 11 referenced/re-acquirable or partially
  included.
- **Source categories**: 12 NASA, 13 non-NASA (ESA / JAXA / USGS / Robbins), 6 mixed
  (multi-provider integrations), remainder project-generated.
- **Verification status**: 41 rows **Verified** (HTTP 200 from the build environment, or the
  included repository file itself), 5 rows **Portal verified** (institutional portal
  confirmed; exact file-level URL blocked to automated fetch — stated explicitly), **0 rows
  unverified**. 11 unique external reference URLs, each with an explicit `domain` column.
- Every row states: data type (Raw/Processed/Derived/Generated), physical inclusion, original
  provider vs platform, retrieval channel, processing script, consuming component, licence,
  and scientific limitations.
- **One dead DOI caught and not published**: the source material's `10.5066/P13YV93V` for the
  Barker LOLA DTMs returned HTTP 404; the catalog instead cites the verified
  `astrogeo-ard` LOLA collection (DOI `10.5066/P9V5JIWH`, CC0) and labels the Barker series
  portal-verified. No invented links anywhere.

## 4. NASA vs external separation

- `references/NASA_REFERENCES.md` — 10 verified NASA-origin/NASA-operated sources (MOLA,
  MRO CTX DTMs, LOLA/SLDEM2015, Diviner, Landsat joint NASA/USGS, ECOSTRESS, VIIRS, EMIT,
  MGS TES, Barker LOLA series), each with mission, repository files, retrieval, licence,
  verification status and honesty notes.
- `references/NON_NASA_REFERENCES.md` — 10 external sources (ESA Copernicus GLO-30 +
  Sentinel-2, JAXA DARTS Kaguya MI + SLDEM2015 co-production, USGS geologic maps + Robbins
  databases + ARD hosting, USGS EarthExplorer, Planetary Computer as distributor, the
  team's Tier-1 Drive workspace), with the producer-vs-platform classification rule enforced.
- The excluded third-party integration is handled per the data-provenance policy: unnamed in
  public material, primary providers traced from shipped metadata, per-dataset licences
  preserved, provenance labeled third-party-derived (`documentation/data_provenance.md` §5).

## 5. Python test results (actually executed)

```
$ cd meridian && python -m pytest tests -q
22 passed, 6 warnings in 5.31 s
```

- 17 mathematical contract tests + 4 packaging portability tests + 1 profile-equivalence test.
- Fresh output shipped at `evidence/reproducibility/pytest_output.txt` (absolute paths
  scrubbed to repository-relative).
- The 6 warnings are documented `RuntimeWarning: Mean of empty slice` emissions from the
  NaN-aware profile computation (expected; covered by the contract tests).

## 6. Experiment execution results (actually executed in this build)

- **Baseline suite** (`runners/run_experiments.py --out runs`, ~55 s on the build machine):
  completed (E1–E6, exit 0). Every scientific value matches the shipped artifact exactly:
  mean τ full-vs-typ 0.1884, mean overlap 0.2811, top-1 agreements 0.12/0.1733, noise τ
  0.9929/0.9868/0.9601 with zero flips, blanking τ 0.5571/0.3753, FeO link r = 0.948 /
  MAE 1.29 wt% / n = 6, ground-truth recovery 5/8 top-5 + 6/8 top-10 (byte-equal
  `ground_truth_summary.json`). The only differences are runtime-derived
  (`runtime_s`, `s_per_target`) — hardware-dependent, as documented.
- **Expanded-pool run** (`runners/run_expanded.py --out runs_expanded`, ~11 min, 87 targets ×
  529-site pool): completed (exit 0). **The full 46,023-row `rankings_expanded.csv` is
  value-identical to the shipped artifact** (target, candidate, rank, S on all rows), as are
  `consensus_expanded.csv` (87 rows) and `baseline_vs_expanded_overlap.csv` (87 rows);
  `expansion_summary.json` differs only in the hardware-dependent runtime keys. Spot-checked
  printed results match: L018 → `survey-atacama-altiplano-25p5S-66p5W` S = 50.9;
  `moon-shackleton-rim` → atacama altiplano survey cell S = 54.7456; L011 → E039; M001 →
  E053; mars-gale → tibet-qaidam survey cell; moon-connecting-ridge → transantarctic survey
  cell.
- **Figure regeneration** (`pipelines/make_figures.py`): 5 PNGs written to `evidence/figures/`,
  verified non-blank (pixel-level check).
- **Frontend data regeneration** (`pipelines/gen_frontend_data.py`): rebuilt
  `meridianResults.ts` (535.8 KB; 616 site records, 75 baseline + 87 expanded rankings,
  4 posteriors) purely from repository artifacts.

## 7. Frontend build results (actually executed)

```
$ cd frontend && npm ci && npm run build
vite v5.x: ✓ built (dist/assets/index-*.js 620.9 KB, index-*.css 8.19 kB)   exit 0
$ npm run preview → HTTP 200; bundle contains REAL_MERIDIAN_OUTPUT,
  MOCK_DEMONSTRATION (labeled), 469 EXPANDED_POOL + 12 HIRES_TARGET records
```

- Production build succeeds with the lockfile (`npm ci` compatible); the dev server and the
  preview both serve the app.
- The default adapter is `realAdapter` (`REAL_MERIDIAN_OUTPUT`); the mock mode is opt-in and
  visibly labeled — verified in the served bundle. No mock values are presented as real.

## 8. Discrepancies found during verification (reported, not silently fixed)

1. **"7 of 8 references in the top 5"** (validation-report narrative) vs the shipped
   artifact: **5 of 8 top-5, 6 of 8 top-10**. The artifact is authoritative and quoted
   everywhere in this repository; the narrative claim is flagged here and in
   `documentation/validation_and_results.md` §3.1.
2. **FeO link "over the 35 lunar sites"** (narrative) vs the shipped GT1 table: **n = 6
   rows**. Quoted as n = 6.
3. **Test-count drift**: the data package's integrity report era says "17 tests", the
   validation PDF says "21", the README says "22". Verified by execution: **22** (17 + 4 + 1,
   the profile-equivalence test added in v1.1).
4. **Dead DOI** `10.5066/P13YV93V` (Barker LOLA DTMs): HTTP 404; not published (see §3).
5. **`expanded_features_12km.csv` ≡ `master_site_feature_matrix.csv`** byte-identical in the
   source package; the duplicate is documented rather than shipped twice.
6. **Stale "46-feature" count** in early drafts superseded by the resolved 137-row feature
   dictionary (51 core / 66 supplementary / 12 contextual / gated + QA).

## 9. Known issues / limitations of the repository itself

- The four competition delivery PDFs are **not included**: their content names the excluded
  third-party integration, and their generator scripts belong to the internal packaging
  pipeline. The equivalent scientific content is this documentation set; the PDFs remain
  available in the original delivery archive.
- The 1,217 Tier-1 release raw files are **not** redistributed (identifiers shipped;
  access controlled by the team's workspace).
- The third-party-derived integration build is not redistributed; its scientific record
  (counts, exclusions, calibration) is shipped and its primary providers traced.
- `frontend/dist/` is a build output (rebuilt locally/by CI); the source of truth is
  `frontend/src/data/meridianResults.ts`, itself regenerable from artifacts.
- `s_per_target`/`runtime_s` in regenerated artifacts vary with hardware; all ranking values
  are deterministic.
- Stage-7 screening needs network access (Planetary Computer); everything else runs offline.
- Code licence is MIT; dataset licences are upstream and documented per dataset (no
  all-data-single-licence claim is made).

## 10. Remaining steps before public publication

1. Create the GitHub repository (name suggestion: **AnalogAtlas**) and push this folder
   (commands below).
2. Fill in the repository **About** description:
   *"A reproducible planetary analog discovery platform that identifies and ranks terrestrial
   environments resembling candidate permanent Moon base locations and Mars sites using
   multi-domain scientific evidence."*
3. Add topics: `nasa-space-apps`, `planetary-science`, `mars`, `moon`, `earth-observation`,
   `remote-sensing`, `scientific-computing`, `geospatial-analysis`, `data-science`, `python`,
   `react`, `planetary-analogues`.
4. If the team chooses to publish individual authorship, update `CITATION.cff` (collective
   "AnalogAtlas Team" is used because no verified individual names/ORCIDs were available).
5. Optional: enable GitHub Pages for `frontend/dist/` if a live demo is desired (static, no
   backend needed).
6. Optional: replace the placeholder `git clone <this repository>` line in `README.md` with
   the final repository URL.

## 11. Publication commands

```bash
cd AnalogAtlas
git init -b main
git add -A
git commit -m "AnalogAtlas — MERIDIAN engine v1.1: planetary analog discovery platform (NASA Space Apps Challenge 2026)"
# create the repository on GitHub (web UI or `gh repo create AnalogAtlas --public --source=. --push`)
git remote add origin git@github.com:<owner>/AnalogAtlas.git
git push -u origin main
```

---

*Verification summary: 22/22 tests passed · baseline suite re-executed with byte-equal
scientific values · expanded run re-executed with matching spot-checked results · frontend
build + preview verified · 0 excluded-source references · 0 machine-specific paths ·
0 AI-tool references · 0 secrets.*
