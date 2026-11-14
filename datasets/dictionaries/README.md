# Data Dictionary

`feature_dictionary.csv` defines every column of `Final_Datasets/core_feature_matrix.csv`:
- **137 features**, each with domain, definition, unit, measurement type
  (MEASURED vs DERIVED), comparison class (UNIVERSAL / WAVELENGTH_TAGGED /
  SUPPORT_DEPENDENT / DATUM_DEPENDENT / BODY_GATED), wavelength tag where applicable,
  algorithm role, and per-body availability (e.g. 'earth 60/60, moon 35/35, mars 40/40').
- Comparison classes drive the pairwise admission taxonomy: WAVELENGTH_TAGGED features
  require L >= 2*posting on BOTH sides (kappa=2); DATUM_DEPENDENT features compare only
  within same-datum bodies; BODY_GATED features (craters, ages) are Moon-Mars only.

## Table inventory (all CSV unless noted)
| Table | Rows | Purpose |
|---|---|---|
| all_sites.csv | 135 | site registry: id, name, body, lat, lon, posting, valid_frac, quality |
| core_feature_matrix.csv | 135 x 137 | THE shipped feature contract consumed by MERIDIAN |
| master_site_feature_matrix.csv | 135 | union incl. suitability streams |
| expanded_features_12km.csv | 135 | 12-km window variant for sensitivity checks |
| supplementary_feature_matrix.csv | 135 | supplementary derived features |
| catalogs_01..09_*.csv | per body | the Tier-1 release catalogs (terrain/mineralogy/geology/craters/spectral/thermal/ice) |
| ground_truth_*.csv | varies | FeO table, elevation anchors, same-recipe checks, reference catalog |
| experiment_*.json/csv | varies | PRISM-program experiment bundles (intermediate evidence) |
