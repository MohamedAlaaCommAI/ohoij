"""Suitability screen: operational-hazard index computed from physical features.

DELIBERATELY SEPARATE from similarity (enforced program contract): illumination,
thermal regime, hazards and ice favorability never enter the fused distance. The
decision plane (similarity x suitability) presents both without mixing them.

H in [0,1]; higher = more operationally favorable. Components:
  h_slope  : 1 - clip(P90 slope / slope_crit)          (lander hazard proxy)
  h_rough  : 1 - clip(1500 m RMS roughness / rough_crit)
  h_relief : 1 - clip(within-window relief / relief_crit)
  h_ice    : ice favorability bonus (Moon polar targets only; 0 otherwise)
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def clip01(x: float) -> float:
    return float(min(max(x, 0.0), 1.0))


def suitability_score(row: pd.Series, cfg) -> dict:
    s = cfg["suitability"]
    w = s["weights"]
    slope = row.get("slope_p90_deg", np.nan)
    rough = row.get("rough_rms_1500m", np.nan)
    relief = row.get("relief_m", np.nan)
    h_slope = 1.0 - clip01(float(slope) / s["slope_crit_deg"]) if np.isfinite(slope) else 0.5
    h_rough = 1.0 - clip01(float(rough) / s["rough_crit_m"]) if np.isfinite(rough) else 0.5
    h_relief = 1.0 - clip01(float(relief) / s["relief_crit_m"]) if np.isfinite(relief) else 0.5
    h_ice = clip01(float(row.get("ice_favorability_0_1", 0.0) or 0.0))
    H = (w["slope"] * h_slope + w["rough"] * h_rough +
         w["relief"] * h_relief + w["ice"] * h_ice)
    return {"H": float(H), "h_slope": h_slope, "h_rough": h_rough,
            "h_relief": h_relief, "h_ice": h_ice}


def decision_quadrant(S: float, H: float, s_chance: float = 36.7944) -> str:
    """Classify a candidate on the decision plane against the chance line."""
    strong = S >= s_chance
    friendly = H >= 0.5
    if strong and friendly:
        return "strong_analog_favorable"
    if strong and not friendly:
        return "strong_analog_hazardous"
    if not strong and friendly:
        return "weak_analog_favorable"
    return "weak_analog_hazardous"


def pareto_frontier(points: list[tuple[float, float]]) -> list[int]:
    """Indices of the non-dominated (max S, max H) candidates."""
    idx = list(range(len(points)))
    front = []
    for i in idx:
        si, hi = points[i]
        dominated = False
        for j in idx:
            if i == j:
                continue
            sj, hj = points[j]
            if sj >= si and hj >= hi and (sj > si or hj > hi):
                dominated = True
                break
        if not dominated:
            front.append(i)
    return sorted(front)
