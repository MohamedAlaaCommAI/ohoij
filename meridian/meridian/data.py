"""Data loading for the AnalogAtlas unified corpus.

Resolves the data root from the shipped releases and loads:
  - core feature matrix (135 x 60, 46 physical features + metadata)
  - supplementary matrix (DSP/texture/shape-quantile blocks)
  - domain catalogs (Moon mineralogy, Mars geology, crater density,
    Earth spectral indices, Earth thermal, Moon ice favorability)
  - ground-truth tables
"""
from __future__ import annotations

import glob
import os
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

# Portable resolution order: explicit env override -> packaged datasets shipped with the
# project (meridian/../data) -> CWD-relative fallbacks. The packaged root is
# computed from this file's location so a fresh extraction works from any CWD.
PACKAGED_ROOT = str(Path(__file__).resolve().parents[1] / "data")
DEFAULT_ROOTS = [
    os.environ.get("MERIDIAN_DATA_ROOT", ""),
    PACKAGED_ROOT,
    "./data",
    ".",
]


def find_file(root: str, *path_parts) -> str | None:
    pat = os.path.join(root, *path_parts)
    hits = glob.glob(pat, recursive=True)
    return sorted(hits)[0] if hits else None


@dataclass
class Corpus:
    core: pd.DataFrame                       # 135 x 60
    supp: pd.DataFrame | None = None
    sites: pd.DataFrame | None = None        # site registry with names/coords
    mineralogy: pd.DataFrame | None = None   # Moon Kaguya MI
    mars_geology: pd.DataFrame | None = None
    craters: pd.DataFrame | None = None
    earth_spectral: pd.DataFrame | None = None
    earth_thermal: pd.DataFrame | None = None
    moon_ice: pd.DataFrame | None = None
    gt_feo: pd.DataFrame | None = None
    provenance: dict = field(default_factory=dict)

    @property
    def scalar_columns(self) -> list[str]:
        meta = {"site", "body", "site_name", "center_lat", "center_lon",
                "posting_m", "valid_frac", "scale_km", "extraction"}
        return [c for c in self.core.columns if c not in meta]

    def hist_columns(self) -> list[str]:
        return [c for c in self.core.columns if c.startswith("slope_hist_")]

    def frame(self, body: str | None = None) -> pd.DataFrame:
        df = self.core
        if body:
            df = df[df["body"] == body]
        return df


CORE_PATTERNS = [
    "**/final_datasets/core_feature_matrix.csv",
    "**/Expanded_Candidates/expanded_corpus.csv",
    "**/Unified_Feature_Matrix/core_feature_matrix.csv",
    "**/core_feature_matrix.csv",
]
SUPP_PATTERNS = [
    "**/final_datasets/supplementary_feature_matrix.csv",
    "**/Unified_Feature_Matrix/supplementary_feature_matrix.csv",
    "**/supplementary_feature_matrix.csv",
]
SITES_PATTERNS = [
    "**/final_datasets/all_sites.csv",
    "**/Site_Catalog/all_sites.csv",
    "**/all_sites.csv",
]


def load_corpus(root: str | None = None, core_filename: str | None = None,
                supp_filename: str | None = None) -> Corpus:
    """Load the unified corpus. ``core_filename``/``supp_filename`` override the file
    names (e.g. ``core_filename="expanded_corpus.csv"`` for the expanded pool);
    resolution order is documented at ``DEFAULT_ROOTS`` and works from a fresh
    extraction with no environment variables or manual path setup."""
    roots = [root] if root else [r for r in DEFAULT_ROOTS if r]

    def _first(patterns):
        for r in roots:
            for pat in patterns:
                f = find_file(r, pat)
                if f:
                    return f
        return None

    core_patterns = CORE_PATTERNS
    supp_patterns = SUPP_PATTERNS
    sites_patterns = SITES_PATTERNS
    if core_filename:
        core_patterns = [f"**/{core_filename}"] + core_patterns
    if supp_filename:
        supp_patterns = [f"**/{supp_filename}"] + supp_patterns
    core_p = _first(core_patterns)
    supp_p = _first(supp_patterns) if supp_filename or True else None
    sites_p = _first(sites_patterns)
    if core_p is None:
        raise FileNotFoundError(
            "core feature matrix not found under any data root; searched roots: "
            + ", ".join(roots)
            + ". Set MERIDIAN_DATA_ROOT or restore the packaged data/ directory.")

    core = pd.read_csv(core_p)
    supp = pd.read_csv(supp_p) if supp_p else None
    sites = pd.read_csv(sites_p) if sites_p else None

    # merge the supplementary elevation-shape quantiles into the core frame so the
    # distribution channel's shape sub-domain is available for all 135 sites
    if supp is not None:
        shape_cols = ["site"] + [c for c in supp.columns if c.startswith("elev_shape_")]
        missing = [c for c in shape_cols if c not in core.columns]
        if len(missing) > 1:
            core = core.merge(supp[shape_cols], on="site", how="left")

    c = Corpus(core=core, supp=supp, sites=sites)

    def _load(attr, patterns):
        for r in roots:
            for p in patterns:
                f = find_file(r, p)
                if f:
                    setattr(c, attr, pd.read_csv(f))
                    c.provenance[attr] = f
                    return
    _load("mineralogy", ["**/catalogs/catalogs_04_Moon_Mineralogy_Catalog.csv",
                         "**/catalogs/04_Moon_Mineralogy_Catalog.csv",
                         "**/Moon/moon_mineralogy_per_site.csv"])
    _load("mars_geology", ["**/catalogs/catalogs_05_Mars_Geology_Catalog.csv", "**/catalogs/05_Mars_Geology_Catalog.csv"])
    _load("craters", ["**/catalogs/catalogs_06_Crater_Density_Catalog.csv", "**/catalogs/06_Crater_Density_Catalog.csv"])
    _load("earth_spectral", ["**/catalogs/catalogs_07_Earth_Spectral_Indices_Catalog.csv", "**/catalogs/07_Earth_Spectral_Indices_Catalog.csv"])
    _load("earth_thermal", ["**/catalogs/catalogs_08_Earth_Thermal_Catalog.csv", "**/catalogs/08_Earth_Thermal_Catalog.csv"])
    _load("moon_ice", ["**/catalogs/catalogs_09_Moon_Ice_Favorability_Catalog.csv", "**/catalogs/09_Moon_Ice_Favorability_Catalog.csv"])
    _load("gt_feo", ["**/ground_truth/gt1_feo_table.csv",
                    "**/ground_truth/ground_truth_gt1_feo_table.csv"])
    return c


def load_ground_truth(root: str | None = None) -> dict[str, pd.DataFrame]:
    roots = [root] if root else [r for r in DEFAULT_ROOTS if r]
    out: dict[str, pd.DataFrame] = {}
    for r in roots:
        for key, pat in [
            ("gt1_feo", "**/ground_truth/gt1_feo_table.csv"),
            ("gt1_feo", "**/ground_truth/ground_truth_gt1_feo_table.csv"),
            ("gt2_elevation", "**/ground_truth/gt2_elevation_table.csv"),
            ("gt2_elevation", "**/ground_truth/ground_truth_gt2_elevation_table.csv"),
            ("gt3_same_recipe", "**/ground_truth/gt3_same_recipe_per_site.csv"),
            ("gt3_same_recipe", "**/ground_truth/ground_truth_gt3_same_recipe_per_site.csv"),
            ("analog_cases", "**/Known_Analog_Cases/analog_reference_cases.csv"),
            ("analog_cases", "**/analog_reference_cases.csv"),
            ("gt_validation", "**/ground_truth_validation_results.csv"),
        ]:
            if key not in out:
                f = find_file(r, pat)
                if f:
                    out[key] = pd.read_csv(f)
    return out
