"""Configuration: every tunable in one place, JSON-overridable."""
import json
from pathlib import Path

DEFAULTS = {
    # data root resolution
    "data_root": None,  # auto-resolved from candidates

    # pool / corpus
    "earth_pool_size": 60,

    # channel C2 (profile)
    "smooth_frac": 0.10,           # kernel bandwidth as fraction of robust scale

    # channel C3 (whitened process block)
    "process_block": [
        "relief_log10", "elev_std_m", "elev_skew", "elev_kurtosis_excess",
        "slope_median_deg", "slope_p90_deg", "slope_std_deg",
        "rough_rms_1500m", "vario_sill_log10", "vario_range_m",
        "vario_fractal_D", "psd_beta", "spatial_entropy_bits",
        "tpi_std_m", "tri_mean_m", "elev_bimodality",
    ],
    "datum_dependent": ["elev_mean_m", "elev_p2_m", "elev_p98_m"],

    # scale floor (audited four-term convention)
    "scale_floor": {"iqr": 1.0, "std": 0.05, "median": 0.05, "maxabs": 1e-3, "absmin": 1e-9},

    # resolution / support
    "kappa": 2.0,                   # Nyquist-class band admission (lambda >= kappa * max posting)
    "posting_decay_base": 16.0,     # exp(-|ln(posting ratio)| / ln base)

    # wavelength tags (meters) for wavelength-tagged features
    "wavelength_tags": {"rough_rms_150m": 150.0, "rough_rms_450m": 450.0,
                        "rough_rms_1500m": 1500.0, "tpi_mean_m": 900.0},

    # reliability
    "rho_floor": 0.02,

    # missing-evidence charge: chance expectation (1.0 in chance units)
    "charge_chance": 1.0,

    # mineral proxy channel cap
    "proxy_weight_cap": 0.5,

    # uncertainty
    "bootstrap_draws": 200,
    "bootstrap_seed": 20261114,
    "feature_uncertainty_frac": 0.05,   # sigma_i = frac * s_i for analytic propagation

    # consensus
    "consensus_arms": ["full", "typicality", "terrain_minimal"],

    # suitability thresholds (documented engineering screen; NOT fused into similarity)
    "suitability": {
        "slope_crit_deg": 10.0,      # P90 slope considered hazardous above this
        "rough_crit_m": 3.0,         # 1500 m RMS roughness threshold
        "relief_crit_m": 1200.0,     # within-window relief threshold
        "weights": {"slope": 0.4, "rough": 0.3, "relief": 0.2, "ice": 0.1},
    },

    # screening (Stage 7)
    "screening": {
        "window_km": 12.0,
        "extended_pool_limit": 100,
        "provider": "planetarycomputer:cop-dem-glo-30",
    },
}


class Config:
    def __init__(self, overrides: dict | None = None, json_path: str | None = None):
        self._d = json.loads(json.dumps(DEFAULTS))  # deep copy
        if json_path:
            with open(json_path) as f:
                self._d.update(json.load(f))
        if overrides:
            for k, v in overrides.items():
                if isinstance(v, dict) and isinstance(self._d.get(k), dict):
                    self._d[k].update(v)
                else:
                    self._d[k] = v

    def __getitem__(self, k):
        return self._d[k]

    def get(self, k, default=None):
        return self._d.get(k, default)

    def as_dict(self):
        return json.loads(json.dumps(self._d))

    # convenience accessors
    @property
    def process_block(self):
        return list(self._d["process_block"])

    @property
    def datum_dependent(self):
        return set(self._d["datum_dependent"])

    @property
    def wavelength_tags(self):
        return dict(self._d["wavelength_tags"])
