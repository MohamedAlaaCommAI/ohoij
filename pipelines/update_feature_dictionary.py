"""Resolve the 46/67 feature-count inconsistency.

The shipped core contract is 51 core-role features (44 with full three-body availability,
7 with documented partial availability). The dictionary documented 67 rows but missed
~50 supplementary-matrix scientific columns. This script:
  1. adds a `contract_tier` column (CORE / SUPPLEMENTARY / CONTEXTUAL / GATED / QA_METADATA),
  2. appends dictionary rows for every shipped scientific column not yet documented,
  3. verifies every column of core_feature_matrix and supplementary_feature_matrix is covered.
Definitions for the added rows come from the documented pipeline (GLCM/Haralick texture,
LBP uniform histogram, Gabor filter bank, wavelet band energies, elevation/slope quantiles,
datum-free shape quantiles, PSD wavelength bands, variogram parameters) — no new science.
"""
import pandas as pd
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DICT = REPO / "datasets" / "dictionaries" / "feature_dictionary.csv"
fd = pd.read_csv(DICT)

core = pd.read_csv(REPO / "meridian/data/final_datasets/core_feature_matrix.csv", nrows=2)
supp = pd.read_csv(REPO / "meridian/data/final_datasets/supplementary_feature_matrix.csv", nrows=2)
core_cols = [c for c in core.columns if c not in
             {"site", "body", "site_name", "center_lat", "center_lon",
              "posting_m", "valid_frac", "scale_km", "extraction"}]
supp_cols = [c for c in supp.columns if c != "site"]

def tier_of(role: str) -> str:
    r = str(role)
    if "CORE_SIMILARITY" in r:
        return "CORE"
    if "context/dossier" in r:
        return "CONTEXTUAL"
    if "Moon-Mars" in r or "NOT_APPLICABLE" in r:
        return "GATED"
    if "maficity" in r:
        return "SUPPLEMENTARY_GATED"
    return "SUPPLEMENTARY"

fd["contract_tier"] = fd["algorithm_role"].map(tier_of)

DEFS = {
    "slope_mean_deg": ("slope", "arithmetic mean of Horn 3x3 slope at native posting", "deg", "DERIVED"),
    "rough_log10": ("terrain", "log10 of the RMS deviation from the 150 m moving mean", "log10(m)", "DERIVED"),
    "psd_gap_fill_fraction": ("spectral", "fraction of the radial PSD filled by interpolation (QA)", "1", "QA"),
    "psd_b1_lam4km_plus_logE": ("spectral", "log radial PSD energy, band lambda >= 4 km", "log10(m^2)", "DERIVED"),
    "psd_b2_lam2_4km_logE": ("spectral", "log radial PSD energy, band 2-4 km", "log10(m^2)", "DERIVED"),
    "psd_b3_lam05_2km_logE": ("spectral", "log radial PSD energy, band 0.5-2 km", "log10(m^2)", "DERIVED"),
    "psd_b4_lam015_05km_logE": ("spectral", "log radial PSD energy, band 150-500 m", "log10(m^2)", "DERIVED"),
    "psd_b5_lam005_015km_logE": ("spectral", "log radial PSD energy, band 50-150 m", "log10(m^2)", "DERIVED"),
    "wav_L1_relE": ("texture", "relative wavelet energy, level 1 (finest)", "1", "DERIVED"),
    "wav_L2_relE": ("texture", "relative wavelet energy, level 2", "1", "DERIVED"),
    "wav_L3_relE": ("texture", "relative wavelet energy, level 3", "1", "DERIVED"),
    "wav_L4_relE": ("texture", "relative wavelet energy, level 4 (coarsest)", "1", "DERIVED"),
    "wav_aniso_L2": ("texture", "wavelet directional anisotropy at level 2", "1", "DERIVED"),
    "vario_range_censored": ("variogram", "spherical-model variogram range (censored fit)", "m", "DERIVED"),
    "vario_sill": ("variogram", "spherical-model variogram sill", "m^2", "DERIVED"),
    "texture_gap_fill_fraction": ("texture", "fraction of texture block filled by interpolation (QA)", "1", "QA"),
    "glcm_contrast": ("texture", "GLCM contrast (Haralick), 32-level quantized relief", "1", "DERIVED"),
    "glcm_homogeneity": ("texture", "GLCM homogeneity (Haralick)", "1", "DERIVED"),
    "glcm_energy": ("texture", "GLCM angular second moment / energy (Haralick)", "1", "DERIVED"),
    "glcm_correlation": ("texture", "GLCM correlation (Haralick)", "1", "DERIVED"),
    "lbp_u8_bin0": ("texture", "LBP 8-bin uniform histogram, bin 0", "1", "DERIVED"),
    "lbp_u8_bin1": ("texture", "LBP 8-bin uniform histogram, bin 1", "1", "DERIVED"),
    "lbp_u8_bin2": ("texture", "LBP 8-bin uniform histogram, bin 2", "1", "DERIVED"),
    "lbp_u8_bin3": ("texture", "LBP 8-bin uniform histogram, bin 3", "1", "DERIVED"),
    "lbp_u8_bin4": ("texture", "LBP 8-bin uniform histogram, bin 4", "1", "DERIVED"),
    "lbp_u8_bin5": ("texture", "LBP 8-bin uniform histogram, bin 5", "1", "DERIVED"),
    "lbp_u8_bin6": ("texture", "LBP 8-bin uniform histogram, bin 6", "1", "DERIVED"),
    "lbp_u8_bin7": ("texture", "LBP 8-bin uniform histogram, bin 7", "1", "DERIVED"),
    "lbp_u8_bin8": ("texture", "LBP 8-bin uniform histogram, bin 8 (non-uniform)", "1", "DERIVED"),
    "lbp_u8_bin9": ("texture", "LBP 8-bin uniform histogram, bin 9 (histogram remainder)", "1", "DERIVED"),
    "gabor_f0_t0": ("texture", "Gabor filter energy, lowest frequency, orientation 0 deg", "1", "DERIVED"),
    "gabor_f0_t45": ("texture", "Gabor filter energy, lowest frequency, orientation 45 deg", "1", "DERIVED"),
    "gabor_f0_t90": ("texture", "Gabor filter energy, lowest frequency, orientation 90 deg", "1", "DERIVED"),
    "gabor_f0_t135": ("texture", "Gabor filter energy, lowest frequency, orientation 135 deg", "1", "DERIVED"),
    "gabor_f1_t0": ("texture", "Gabor filter energy, mid frequency, orientation 0 deg", "1", "DERIVED"),
    "gabor_f1_t45": ("texture", "Gabor filter energy, mid frequency, orientation 45 deg", "1", "DERIVED"),
    "gabor_f1_t90": ("texture", "Gabor filter energy, mid frequency, orientation 90 deg", "1", "DERIVED"),
    "gabor_f1_t135": ("texture", "Gabor filter energy, mid frequency, orientation 135 deg", "1", "DERIVED"),
    "gabor_f2_t0": ("texture", "Gabor filter energy, highest frequency, orientation 0 deg", "1", "DERIVED"),
    "gabor_f2_t45": ("texture", "Gabor filter energy, highest frequency, orientation 45 deg", "1", "DERIVED"),
    "gabor_f2_t90": ("texture", "Gabor filter energy, highest frequency, orientation 90 deg", "1", "DERIVED"),
    "gabor_f2_t135": ("texture", "Gabor filter energy, highest frequency, orientation 135 deg", "1", "DERIVED"),
    "gabor_total": ("texture", "total Gabor filter-bank energy", "1", "DERIVED"),
    "edge_energy": ("texture", "gradient-magnitude energy (Sobel)", "1", "DERIVED"),
    "edge_density": ("texture", "fraction of cells above gradient threshold", "1", "DERIVED"),
    "elev_q05": ("terrain", "5th percentile of window elevations (DATUM_DEPENDENT)", "m", "DERIVED"),
    "elev_q10": ("terrain", "10th percentile of window elevations (DATUM_DEPENDENT)", "m", "DERIVED"),
    "elev_q25": ("terrain", "25th percentile of window elevations (DATUM_DEPENDENT)", "m", "DERIVED"),
    "elev_q50": ("terrain", "median window elevation (DATUM_DEPENDENT)", "m", "DERIVED"),
    "elev_q75": ("terrain", "75th percentile of window elevations (DATUM_DEPENDENT)", "m", "DERIVED"),
    "elev_q90": ("terrain", "90th percentile of window elevations (DATUM_DEPENDENT)", "m", "DERIVED"),
    "elev_q95": ("terrain", "95th percentile of window elevations (DATUM_DEPENDENT)", "m", "DERIVED"),
    "elev_shape_q05": ("terrain", "5th percentile of elevation relative to window relief (datum-free shape)", "1", "DERIVED"),
    "elev_shape_q10": ("terrain", "10th percentile of elevation relative to window relief (datum-free shape)", "1", "DERIVED"),
    "elev_shape_q25": ("terrain", "25th percentile of elevation relative to window relief (datum-free shape)", "1", "DERIVED"),
    "elev_shape_q50": ("terrain", "median elevation relative to window relief (datum-free shape)", "1", "DERIVED"),
    "elev_shape_q75": ("terrain", "75th percentile of elevation relative to window relief (datum-free shape)", "1", "DERIVED"),
    "elev_shape_q90": ("terrain", "90th percentile of elevation relative to window relief (datum-free shape)", "1", "DERIVED"),
    "elev_shape_q95": ("terrain", "95th percentile of elevation relative to window relief (datum-free shape)", "1", "DERIVED"),
    "slope_q05": ("terrain", "5th percentile of slope", "deg", "DERIVED"),
    "slope_q10": ("terrain", "10th percentile of slope", "deg", "DERIVED"),
    "slope_q25": ("terrain", "25th percentile of slope", "deg", "DERIVED"),
    "slope_q50": ("terrain", "median slope (duplicate of slope_median_deg kept for supp schema)", "deg", "DERIVED"),
    "slope_q75": ("terrain", "75th percentile of slope", "deg", "DERIVED"),
    "slope_q90": ("terrain", "90th percentile of slope (duplicate of slope_p90_deg kept for supp schema)", "deg", "DERIVED"),
    "slope_q95": ("terrain", "95th percentile of slope", "deg", "DERIVED"),
}
QA = {"n_features", "status", "qa_gate", "n_grid"}

have = set(fd["feature_id"])
new_rows = []
for c in supp_cols:
    if c in have or c in QA:
        continue
    dom, dfn, unit, mtype = DEFS[c]
    wl = ""
    if c.startswith(("psd_b", "wav_", "gabor", "glcm", "lbp", "edge", "elev_shape", "elev_q", "slope_q", "rough_log10")):
        cls = "SUPPORT_DEPENDENT" if c.startswith(("psd_b", "gabor", "glcm", "lbp", "edge", "slope_q", "wav_aniso")) else "WAVELENGTH_TAGGED" if c.startswith(("psd_b", "wav_L")) else "UNIVERSAL"
        if c.startswith("elev_q"):
            cls = "DATUM_DEPENDENT"
    else:
        cls = "UNIVERSAL"
    new_rows.append({
        "feature_id": c, "feature_name": c, "feature_domain": dom, "definition": dfn,
        "unit": unit, "measurement_type": mtype, "comparison_class": cls,
        "wavelength_m": "", "algorithm_role": "SUPPLEMENTARY (supplementary matrix; whitened/profile channels on demand)",
        "availability": "supplementary matrix only (not in the 51-feature core contract)",
        "contract_tier": "SUPPLEMENTARY",
    })
fd2 = pd.concat([fd, pd.DataFrame(new_rows)], ignore_index=True)
for c in QA:
    fd2 = pd.concat([fd2, pd.DataFrame([{
        "feature_id": c, "feature_name": c, "feature_domain": "qa",
        "definition": f"per-window QA metadata ({c})", "unit": "", "measurement_type": "QA",
        "comparison_class": "QA_METADATA", "wavelength_m": "", "algorithm_role":
        "QA_METADATA (never fused)", "availability": "supplementary matrix only",
        "contract_tier": "QA_METADATA"}])], ignore_index=True)

fd2.to_csv(DICT, index=False)

# coverage verification
dict_ids = set(fd2["feature_id"])
missing_core = [c for c in core_cols if c not in dict_ids]
missing_supp = [c for c in supp_cols if c not in dict_ids]
tier_counts = fd2["contract_tier"].value_counts().to_dict()
core_tiers = fd2[fd2.feature_id.isin(core_cols)]["contract_tier"].value_counts().to_dict()
print("dictionary rows:", len(fd2), "| tiers:", tier_counts)
print("core-matrix coverage: missing =", missing_core or "NONE")
print("supp-matrix coverage: missing =", missing_supp or "NONE")
print("core-matrix tier breakdown:", core_tiers)
