# Data Integrity Report (regenerated for the AnalogAtlas repository, 2026-11-14)

- Data files shipped: **70**
- Total volume: **10.85 MB**
- Hash: SHA-256 (recomputed from the shipped repository tree; supersedes the source
  package's MD5 report, which referenced pre-build filenames)
- Corrupted files: none detected (all CSV/JSON parsed during the build; see
  FINAL_REPOSITORY_AUDIT.md)
- Duplicate resolution vs the source package:
  - `expanded_features_12km.csv` was byte-identical to `master_site_feature_matrix.csv`
    -> only the master matrix is shipped;
  - `evidence/expansion_summary.json`, `consensus_expanded.csv`,
    `baseline_vs_expanded_overlap.csv` were byte-identical to the expanded_run copies
    -> only `evidence/experiment_results/expanded_run/` is shipped;
  - `rankings_full_corpus.csv` ships once (`meridian/data/baseline_runs/`), consumed by
    the engine and the frontend generator;
  - `catalogs_moon_terrain_stats_corrected.csv` intentionally supersedes columns of
    `catalogs_02` (both preserved; corrected file authoritative).

| File | Size (bytes) | SHA-256 |
|---|---|---|
| meridian/data/baseline_runs/rankings_full_corpus.csv | 515138 | `7778206179a9fef1…` |
| meridian/data/catalogs/catalogs_01_Earth_Terrain_Catalog.csv | 20438 | `6837dfb0cc44ad0c…` |
| meridian/data/catalogs/catalogs_02_Moon_Terrain_Catalog.csv | 12098 | `22913d6cf811bb3a…` |
| meridian/data/catalogs/catalogs_03_Mars_Terrain_Catalog.csv | 13695 | `56c8ae6ccbf6379c…` |
| meridian/data/catalogs/catalogs_04_Moon_Mineralogy_Catalog.csv | 2761 | `699ea05034e124c5…` |
| meridian/data/catalogs/catalogs_05_Mars_Geology_Catalog.csv | 10440 | `2ef3f49aa9de33c9…` |
| meridian/data/catalogs/catalogs_06_Crater_Density_Catalog.csv | 17811 | `2eeb1b50cb4abe6f…` |
| meridian/data/catalogs/catalogs_07_Earth_Spectral_Indices_Catalog.csv | 8322 | `3c0b7951dd8167f9…` |
| meridian/data/catalogs/catalogs_08_Earth_Thermal_Catalog.csv | 2971 | `aa7f3ea8d4935c93…` |
| meridian/data/catalogs/catalogs_09_Moon_Ice_Favorability_Catalog.csv | 1464 | `ad7e841a9692a9a9…` |
| meridian/data/catalogs/catalogs_Site_Feature_Catalog.csv | 49821 | `d225b0911ae29e3e…` |
| meridian/data/catalogs/catalogs_moon_terrain_stats_corrected.csv | 7401 | `b37597de1e1f869c…` |
| meridian/data/expanded/expanded_calibration_table.csv | 2161 | `02c1fc04b31b1d49…` |
| meridian/data/expanded/expanded_environment_context.csv | 62831 | `3f39c9853e6fcb57…` |
| meridian/data/expanded/expanded_excluded_windows.csv | 37913 | `cc3ee272641f6192…` |
| meridian/data/expanded/expanded_integration_summary.json | 1271 | `502a13a77cba3524…` |
| meridian/data/expanded/expanded_window_metadata.csv | 98521 | `ad80b7d32cc7e318…` |
| meridian/data/final_datasets/all_sites.csv | 33203 | `2123073413c9b080…` |
| meridian/data/final_datasets/core_feature_matrix.csv | 121524 | `18c449d7db874d23…` |
| meridian/data/final_datasets/expanded_corpus.csv | 319828 | `4c95e26a320dfcda…` |
| meridian/data/final_datasets/expanded_features_12km.csv | 238025 | `a2639f416c39c020…` |
| meridian/data/final_datasets/master_site_feature_matrix.csv | 238025 | `a2639f416c39c020…` |
| meridian/data/final_datasets/supplementary_feature_matrix.csv | 117181 | `8cdcacfda4800381…` |
| meridian/data/ground_truth/analog_reference_cases.csv | 1923 | `c356c3b58d6b0724…` |
| meridian/data/ground_truth/ground_truth_gt1_feo_table.csv | 380 | `c42f56eb2bdf7b53…` |
| meridian/data/ground_truth/ground_truth_gt2_elevation_table.csv | 494 | `96618d55f02af0da…` |
| meridian/data/ground_truth/ground_truth_gt3_same_recipe_per_site.csv | 4410 | `bc5291808faf6a68…` |
| meridian/data/ground_truth/ground_truth_reference_catalog.csv | 2567 | `1466d9b2e5af8e01…` |
| meridian/data/ground_truth/ground_truth_validation_results.csv | 1558 | `5b138414f6ac3383…` |
| datasets/dictionaries/README.md | 1520 | `a50361c3f845732b…` |
| datasets/dictionaries/feature_dictionary.csv | 31788 | `22ebb05637cd05c2…` |
| datasets/metadata/Dataset_Catalog_drive_manifest.json | 258842 | `27d06d957e60478b…` |
| datasets/metadata/comparison_compatibility_matrix.csv | 1589 | `33e73fdf5b72eea6…` |
| datasets/metadata/site_summary.csv | 33203 | `2123073413c9b080…` |
| datasets/metadata/traceability_matrix.csv | 1295 | `f6800c532c0175e3…` |
| datasets/release_bundles/experiments_bootstrap_stability.json | 701 | `68227f025eda745a…` |
| datasets/release_bundles/experiments_corpus_sites.csv | 53773 | `5bc9564f0e4b12b1…` |
| datasets/release_bundles/experiments_experimentA_summary.json | 2823 | `7dc7d345ab853618…` |
| datasets/release_bundles/experiments_explanations.json | 47330 | `dbfa27a5a6d95ade…` |
| datasets/release_bundles/experiments_portfolio_and_consensus.json | 30669 | `77eddb3c1e217ec7…` |
| datasets/release_bundles/experiments_posteriors.json | 162585 | `28f955484d2e3284…` |
| datasets/release_bundles/experiments_prismL_posteriors.json | 11780 | `70bd76db63c757f8…` |
| datasets/release_bundles/experiments_rankings.csv | 100051 | `2e9c828b169b1375…` |
| datasets/release_bundles/experiments_rankings_all_methods_12km.csv | 41012 | `69b92c2f2f999b2d…` |
| datasets/release_bundles/experiments_robustness_suite.json | 737 | `600e46e589f33ca3…` |
| datasets/release_bundles/experiments_summary.json | 897 | `73673e9383e82564…` |
| datasets/release_bundles/experiments_synthetic_twins.json | 356 | `7d256d94263d8493…` |
| datasets/release_bundles/ground_truth_ground_truth.json | 23462 | `2dd2d211fcbdfb33…` |
| evidence/baseline_vs_expanded_overlap.csv | 24277 | `99c6d3ab8c516978…` |
| evidence/consensus_expanded.csv | 8041 | `df042ead7a800976…` |
| evidence/environment.json | 333 | `d9930a73ab719ca4…` |
| evidence/experiment_results/baseline_run/ablation_study.csv | 3345 | `b8ab1c0ea088b73e…` |
| evidence/experiment_results/baseline_run/consensus_summary.csv | 8278 | `4daea07e5b51d8fd…` |
| evidence/experiment_results/baseline_run/experiment_summary.json | 311 | `508f1347df68e24d…` |
| evidence/experiment_results/baseline_run/ground_truth_reference_recovery.csv | 711 | `af478178d9101d90…` |
| evidence/experiment_results/baseline_run/ground_truth_summary.json | 2148 | `6385200d428982b5…` |
| evidence/experiment_results/baseline_run/mineral_proxy_ablation.csv | 922 | `1ab7faac1bbfce1e…` |
| evidence/experiment_results/baseline_run/robustness_blanking.csv | 871 | `f82900b0fd4e854c…` |
| evidence/experiment_results/baseline_run/robustness_noise.csv | 1276 | `1d947dc2623919e7…` |
| evidence/experiment_results/baseline_run/robustness_pool_resampling.csv | 337 | `77d33889b73554c3…` |
| evidence/experiment_results/baseline_run/robustness_summary.json | 373 | `1b534571ec7cfa98…` |
| evidence/experiment_results/baseline_run/runtime_profile.json | 234 | `95958fe46fc332d1…` |
| evidence/experiment_results/baseline_run/uncertainty_flagships.csv | 20923 | `18243c35ccffc409…` |
| evidence/experiment_results/expanded_run/baseline_vs_expanded_overlap.csv | 24277 | `99c6d3ab8c516978…` |
| evidence/experiment_results/expanded_run/consensus_expanded.csv | 8041 | `df042ead7a800976…` |
| evidence/experiment_results/expanded_run/expansion_summary.json | 1143 | `d6a0172ebe69de8c…` |
| evidence/experiment_results/expanded_run/rankings_expanded.csv | 7994353 | `7981911f32b922a2…` |
| evidence/experiment_summary.json | 311 | `508f1347df68e24d…` |
| evidence/reproducibility/environment.json | 333 | `d9930a73ab719ca4…` |
| evidence/reproducibility/pytest_output.txt | 990 | `d97e7006244279c1…` |
