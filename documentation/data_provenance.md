# Data Provenance — the Complete Data Flow

This document explains where every byte of AnalogAtlas data came from, how it was
transformed, and where each result goes. Field-level per-dataset records live in
[`references/DATA_PROVENANCE.csv`](../references/DATA_PROVENANCE.csv) (+ `.json`);
NASA sources are separated in [`references/NASA_REFERENCES.md`](../references/NASA_REFERENCES.md)
and external sources in [`references/NON_NASA_REFERENCES.md`](../references/NON_NASA_REFERENCES.md).

## 1. The flow at a glance

```
Original data provider          Acquisition platform         What is shipped here
──────────────────────          ────────────────────         ─────────────────────
ESA Copernicus GLO-30    ──►   Planetary Computer STAC  ──►  processed features only
NASA/JAXA SLDEM2015+LOLA ──►   NASA PDS Imaging Node    ──►  processed features only
NASA MOLA MEGDR          ──►   NASA PDS Imaging Node    ──►  processed features only
NASA/USGS CTX DTMs (ARD) ──►   astrogeo-ard S3/STAC     ──►  per-window features only
JAXA Kaguya MI           ──►   JAXA DARTS               ──►  processed FeO/maficity only
USGS geologic maps       ──►   USGS Astrogeology        ──►  per-site map-unit ages only
Robbins crater DBs       ──►   USGS Astrogeology        ──►  per-site density summaries only
ESA Sentinel-2           ──►   Copernicus portals       ──►  per-site spectral indices only
NASA/USGS Landsat        ──►   USGS EarthExplorer       ──►  per-site LST summaries only
NASA ECOSTRESS/VIIRS/EMIT ──►  NASA LP DAAC             ──►  per-window context (never fused)
NASA MGS TES / Diviner   ──►   NASA PDS                 ──►  per-window context (never fused)
        │
        ▼
Tier-1 competition release (team Google Drive workspace, 1,217 files inventoried —
identifiers shipped, raw files NOT redistributed)
        │  12-km AEQD windows · unit harmonization · feature extraction
        ▼
final_datasets/ (core 135×137 matrix, supplementary, master, expanded 616-row corpus,
all_sites registry)  +  catalogs/ (9 release catalogs + registry)
        │
        ▼
MERIDIAN engine (meridian/runners/run_experiments.py baseline · run_expanded.py expanded)
        │
        ├── evidence/experiment_results/baseline_run/  (rankings, consensus, ablations,
        │                                               robustness, posteriors, ground truth)
        └── evidence/experiment_results/expanded_run/  (529-site pool, 87 targets)
        │
        ▼
pipelines/gen_frontend_data.py → frontend/src/data/meridianResults.ts → static site
```

**Key distinction (categories A–D):**

| Category | Meaning | Examples |
|---|---|---|
| A — physically included | files inside this repository | all catalogs, matrices, ground-truth tables, run artifacts, window metadata |
| B — referenced, not included | identifiers shipped, originals not redistributed | the 1,217-file Tier-1 release inventory (`datasets/metadata/Dataset_Catalog_drive_manifest.json`) |
| C — processed | derived from upstream mission data by the project | all 11 catalogs, the feature matrices, maficity ranks |
| D — algorithm-generated | MERIDIAN outputs | rankings, consensus, posteriors, robustness artifacts, calibration tables |

A manifest entry never makes a file "included": the Tier-1 release (category B) is
documented by its Drive identifiers precisely because its raw files are **not** shipped.

## 2. NASA vs non-NASA at a glance

- **NASA**: MOLA MEGDR, MRO CTX DTMs (NASA/USGS joint), LRO LOLA + SLDEM2015 (joint with
  JAXA) + Diviner + Barker south-polar DEM models, MGS TES, ECOSTRESS/VIIRS/EMIT (LP DAAC),
  Landsat (joint NASA/USGS).
- **Non-NASA**: Copernicus GLO-30 and Sentinel-2 (ESA), Kaguya MI (JAXA), USGS geologic
  maps and the USGS-hosted Robbins crater databases, the Planetary Computer STAC platform
  (distributor only), and the team's own Drive release workspace.
- Full tables with domains, licences and verification status:
  [NASA_REFERENCES.md](../references/NASA_REFERENCES.md) ·
  [NON_NASA_REFERENCES.md](../references/NON_NASA_REFERENCES.md).

## 3. What is included vs what must be re-acquired

**Included (run everything offline):** all processed catalogs, feature matrices, ground
truth, expanded-pool metadata, and the shipped run artifacts. `pytest`, the baseline
experiment suite and the frontend need **no network and no credentials**.

**Not included (documented for independent re-acquisition):** the global upstream rasters
(GLO-30, SLDEM2015, MOLA MEGDR, CTX DTMs, Kaguya MI maps, Sentinel-2 imagery, Landsat
scenes), and the 1,217 raw Tier-1 release files. Every one has a verified or portal-verified
acquisition channel in the reference tables. Stage-7 screening re-acquires GLO-30 live via
Planetary Computer (no credentials; short-lived SAS tokens).

## 4. Processing chain (per evidence domain)

- **Terrain (all bodies)** — body DEMs → 12 km × 12 km windows co-registered in
  azimuthal-equidistant projection → relief/elevation percentiles, Horn 3×3 slope,
  wavelength-tagged RMS roughness (150/450/1500 m), TPI (900 m), TRI, curvature, hypsometric
  variables, bimodality, variogram parameters, radial PSD slope, spatial entropy. Wavelength
  tags are physical: a feature at wavelength L is comparable only when both postings satisfy
  L ≥ 2·p (κ=2). Missing/inadmissible content is charged at the chance distance or excluded
  pairwise — never imputed.
- **Mineralogy/geology (ordinal proxies)** — Kaguya MI FeO wt% → ordinal maficity ranks
  (percentile geometry); Sentinel-2 indices → Earth-side maficity proxy; USGS map-unit ages →
  ordinal ages. C5 is weight-capped (0.5) and gated to the pairs where both sides exist.
- **Crater record** — Robbins databases → craters ≥ 1 km in a 1.5° window → counts + log10
  density; gated Moon↔Mars only (Earth's record is eroded — excluded from numerator AND
  denominator).
- **Suitability streams (never fused)** — Landsat LST (Earth), PSR/illumination ice
  favorability (Moon, LOLA/Diviner), DEM hazard proxies → H index with weights
  0.4/0.3/0.2/0.1 (slope/roughness/relief/ice).
- **Expanded pool (v1.1)** — 469 Earth windows + 12 high-resolution targets integrated under
  the same 12-km/30 m conventions as the baseline pool: four definition-verified scalars +
  weighted-rebinned 16-bin slope histogram; everything else stays NaN and is charged at the
  chance distance by the unchanged engine. Calibration evidence ships in
  `expanded_calibration_table.csv`. See §5.

## 5. Third-party-derived material — the honesty section

A portion of the v1.1 expanded pool was ingested through a third-party processing package.
This repository does not cite that package in public-facing material, but provenance is
never falsified:

1. The primary providers are traced from the shipped per-row metadata
   (`expanded_window_metadata.csv`, column `source_dataset_id`): ESA Copernicus GLO-30
   (469 Earth rows), NASA/USGS Barker LOLA south-polar DTMs (8 lunar rows), NASA/USGS MRO
   CTX controlled DTMs (4 Mars rows).
2. Per-dataset licences (CC0 for the NASA/USGS ARD collections — verified on the AWS Open
   Data registry pages; free-use-with-attribution for Copernicus GLO-30) permit the
   redistribution of the per-window derived features shipped here. The rasters themselves
   are not redistributed.
3. The integration's scientific record (counts, exclusions, calibration deltas, QA) ships in
   `meridian/data/expanded/` and `evidence/experiment_results/expanded_run/`.
4. Identifier-level changes made during this repository build are itemized in
   [FINAL_REPOSITORY_AUDIT.md](../FINAL_REPOSITORY_AUDIT.md) — measurement values are
   untouched.

## 6. Known data-quality issues (preserved, not hidden)

- E009 (Don Juan Pond) and E013 (Farafra Oasis) carry low valid-pixel fractions
  (0.40 / 0.34), flagged `QA_LOW_VALID_FRACTION`; reliability weighting reflects it.
- One Earth site lacks Sentinel-2 coverage: maficity proxy explicitly missing, never imputed.
- Kaguya MI stops at ±50° latitude: no lunar site inside the cap uses the mineral channel.
- South-polar lunar windows include scenes with valid fractions 0.04–0.52 (LOLA sparsity in
  permanent shadow), flagged per-window.
- Mars comparisons are bounded by the 463 m MOLA posting; fine bands are excluded pairwise.
- `vario_fractal_D` is unavailable for one Earth window (degenerate variogram fit); the
  whitened channel excludes the feature for that pair while the profile channel charges
  chance.

## 7. Integrity verification

`datasets/DATA_INTEGRITY_REPORT.md` carries SHA-256 checksums of every shipped dataset file
(recomputed for this repository's layout), the file counts per layer, and the duplicate
resolution notes (e.g. `expanded_features_12km.csv` was byte-identical to
`master_site_feature_matrix.csv` in the source package and is not duplicated here).
