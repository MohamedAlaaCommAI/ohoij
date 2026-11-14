"""Comparability taxonomy: code-enforced classes and pairwise admission.

Classes (extending the audited Caliper/Sage taxonomy):
  UNIVERSAL          datum-free shape/integral statistics      -> always admissible
  WAVELENGTH_TAGGED  carries a physical wavelength lambda      -> admissible iff
                     lambda >= kappa * max(posting_T, posting_C)
  DATUM_DEPENDENT    absolute-elevation statistics             -> never cross-body
  DISTRIBUTION       distribution-valued evidence (histograms, quantile shapes) -> always
  BODY_GATED         defined only on some bodies (maficity, cratering, age)
  CONTEXT            never fused (thermal, ice, land cover, climate)
"""
from __future__ import annotations

from dataclasses import dataclass

UNIVERSAL = "UNIVERSAL"
WAVELENGTH_TAGGED = "WAVELENGTH_TAGGED"
DATUM_DEPENDENT = "DATUM_DEPENDENT"
DISTRIBUTION = "DISTRIBUTION"
BODY_GATED = "BODY_GATED"
CONTEXT = "CONTEXT"

DISTRIBUTION_SPECS = {
    # channel-4 distribution features: (name, kind, support source)
    "slope_hist": ("slope_hist", "histogram16", None),
    "elev_shape": ("elev_shape", "quantile7", None),
}

BODY_GATED_FEATURES = {
    "maficity_rank": {"moon", "earth"},
    "feo_wt_pct": {"moon", "earth"},
    "iron_oxide_ratio": {"earth"},
    "swir_ratio": {"earth"},
    "crater_density": {"moon", "mars"},
    "geologic_age": {"moon", "mars"},
    "ice_favorability": {"moon"},
}


@dataclass(frozen=True)
class FeatureSpec:
    name: str
    cls: str
    wavelength_m: float | None = None


class Taxonomy:
    """Holds feature specs and decides pairwise admission."""

    def __init__(self, specs: list[FeatureSpec], kappa: float = 2.0):
        self.specs = {s.name: s for s in specs}
        self.kappa = kappa

    @classmethod
    def from_columns(cls, scalar_columns, wavelength_tags, datum_dependent, kappa=2.0):
        specs = []
        for c in scalar_columns:
            if c in wavelength_tags:
                specs.append(FeatureSpec(c, WAVELENGTH_TAGGED, float(wavelength_tags[c])))
            elif c in datum_dependent:
                specs.append(FeatureSpec(c, DATUM_DEPENDENT))
            else:
                specs.append(FeatureSpec(c, UNIVERSAL))
        return cls(specs, kappa=kappa)

    def admit(self, feature: str, body_t: str, body_c: str,
              posting_t: float, posting_c: float, extent_t: float | None = None,
              extent_c: float | None = None) -> tuple[bool, str]:
        """Return (admitted, reason). Reasons are machine-readable."""
        spec = self.specs.get(feature)
        if spec is None:
            return False, "unknown_feature"
        pmax = max(posting_t, posting_c)
        if spec.cls == UNIVERSAL:
            return True, "universal"
        if spec.cls == WAVELENGTH_TAGGED:
            lam = spec.wavelength_m
            if lam < self.kappa * pmax:
                return False, f"wavelength_inadmissible(lambda {lam:.0f}m < {self.kappa}x{pmax:.0f}m)"
            if extent_t is not None and extent_c is not None:
                if min(extent_t, extent_c) / 2.0 < lam:
                    return False, "window_too_small_for_wavelength"
            return True, "wavelength_admissible"
        if spec.cls == DATUM_DEPENDENT:
            if body_t != body_c:
                return False, "datum_dependent_cross_body"
            return True, "datum_same_body"
        if spec.cls == DISTRIBUTION:
            return True, "distribution"
        if spec.cls == BODY_GATED:
            bodies = BODY_GATED_FEATURES.get(feature, set())
            if body_t in bodies and body_c in bodies:
                return True, "body_gated_ok"
            return False, f"body_gated_missing_on_{body_t}_or_{body_c}"
        return False, "context_never_fused"

    def admissible_columns(self, body_t: str, body_c: str,
                           posting_t: float, posting_c: float,
                           extent_t=None, extent_c=None) -> list[str]:
        out = []
        for name, spec in self.specs.items():
            ok, _ = self.admit(name, body_t, body_c, posting_t, posting_c, extent_t, extent_c)
            if ok:
                out.append(name)
        return out
