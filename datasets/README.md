# Datasets — Data-Release Documentation Layer

This folder documents the scientific data shipped in the repository. The engine-consumed
copies live in [`../meridian/data/`](../meridian/data/) (packaged, portable); the
**field-level provenance catalog** lives in [`../references/DATA_PROVENANCE.csv`](../references/DATA_PROVENANCE.csv)
(+ `.json`); NASA vs external sources are separated in
[`../references/NASA_REFERENCES.md`](../references/NASA_REFERENCES.md) and
[`../references/NON_NASA_REFERENCES.md`](../references/NON_NASA_REFERENCES.md). One canonical
copy of every dataset exists in the repository — nothing here duplicates engine data.

## Contents

| Folder / file | Contents |
|---|---|
| `DATA_INTEGRITY_REPORT.md` | SHA-256 checksums and sizes of every shipped data file (70 files, ~10.9 MB), duplicate-resolution notes |
| `metadata/site_summary.csv` | 135-site registry with geology/geomorphology descriptions, AOI definition, effective resolution, QA status |
| `metadata/comparison_compatibility_matrix.csv` | pairwise comparison policy per feature type (COMMON_DERIVED / PROXY_ORDINAL / NOT_APPLICABLE) |
| `metadata/Dataset_Catalog_drive_manifest.json` | inventory of the 1,217-file Tier-1 competition data release (Drive file IDs + internal paths). **Identifiers only — the raw release files are not redistributed** |
| `metadata/traceability_matrix.csv` | dataset → original source → acquisition channel → Drive ID → final use |
| `dictionaries/feature_dictionary.csv` | the feature contract: 137 documented rows (51 core / 66 supplementary / 12 contextual / gated + QA), each with domain, definition, unit, comparison class, availability |
| `dictionaries/README.md` | dictionary conventions and table inventory |
| `release_bundles/` | Tier-1 PRISM-program experiment bundles (corpus sites, summaries, bootstrap stability, posteriors, robustness suite, synthetic twins) — preserved as shipped |

## Data categories (A–D)

- **A — physically included**: all catalogs, matrices, ground-truth tables, expanded-pool
  metadata, run artifacts (`meridian/data/`, `evidence/experiment_results/`).
- **B — referenced, not included**: the 1,217 Tier-1 release raw files (identifiers above)
  and the global upstream mission rasters (GLO-30, SLDEM2015, MOLA MEGDR, CTX DTMs, Kaguya MI
  maps, Sentinel-2, Landsat). Acquisition channels are documented per dataset in the
  provenance catalog.
- **C — processed**: everything derived from upstream mission data by the project
  (catalogs, matrices, maficity ranks).
- **D — algorithm-generated**: MERIDIAN outputs (rankings, consensus, posteriors, robustness,
  calibration tables).

## Licensing

The repository's code is MIT (`LICENSE`). The processed tables are project-generated; the
underlying mission data remain under their upstream terms — NASA PDS (public domain), CC0 1.0
for the NASA/USGS `astrogeo-ard` collections, JAXA DARTS terms (open scientific use with
attribution), Copernicus open licence (free use with attribution), USGS public-domain data
policy. Per-dataset licence records: [`../references/DATA_PROVENANCE.csv`](../references/DATA_PROVENANCE.csv)
(column `license`). No licence or attribution is asserted beyond what the shipped metadata
supports.
