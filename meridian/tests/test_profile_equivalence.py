"""Contract: the profile fast path is numerically identical to the reference path.

d_profile used to rebuild the target-independent pool profile matrix for every
out-of-pool pair; it now computes only the target profile via profile_for_target.
This test pins the equivalence so the optimization can never change results."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from meridian.calibration import profile_for_target, robust_scales, smoothed_profiles


@pytest.fixture()
def pool():
    rng = np.random.default_rng(7)
    df = pd.DataFrame({
        "relief_m": rng.lognormal(6, 1, 40),
        "slope_median_deg": rng.uniform(0.5, 20, 40),
        "slope_p90_deg": rng.uniform(1, 35, 40),
        "rough_rms_150m": rng.lognormal(0, 1, 40),
    })
    df.loc[3, "rough_rms_150m"] = np.nan  # NaN-aware mean path
    return df


def test_target_profile_equals_reference(pool):
    scales = robust_scales(pool, list(pool.columns), {})
    target = pool.iloc[0] * 1.37  # arbitrary out-of-pool row
    fast = profile_for_target(pool, list(pool.columns), scales, 0.10, target_values=target)
    _, ref = smoothed_profiles(pool, list(pool.columns), scales, 0.10,
                               target_values=target)
    assert np.allclose(fast, ref, rtol=0, atol=0)  # bitwise identical, not just close
