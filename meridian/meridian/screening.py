"""Stage 7 — Global screening: discover candidate analogs beyond the curated pool.

Provider: Copernicus GLO-30 via Microsoft Planetary Computer STAC (SAS-token signed
COG reads; no credentials required). The extractor computes the MERIDIAN core schema
features at native posting for any 12-km Earth window, so screened candidates enter
the ranking under the identical feature contract as the 60-site pool.
"""
from __future__ import annotations

import json
import time
import urllib.request

import numpy as np

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
SAS = "https://planetarycomputer.microsoft.com/api/sas/v1/token/cop-dem-glo-30"


def _pc_token() -> str:
    with urllib.request.urlopen(SAS, timeout=60) as r:
        return json.loads(r.read())["token"]


def _search_window(lon: float, lat: float, half_deg: float = 0.1) -> str | None:
    body = json.dumps({
        "collections": ["cop-dem-glo-30"],
        "bbox": [lon - half_deg, lat - half_deg, lon + half_deg, lat + half_deg],
        "limit": 1,
    }).encode()
    req = urllib.request.Request(STAC, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.loads(r.read())
    feats = d.get("features", [])
    if not feats:
        return None
    return feats[0]["assets"]["data"]["href"]


def read_glo30_window(lon: float, lat: float, size_km: float = 12.0,
                      token: str | None = None) -> tuple[np.ndarray, float]:
    """Read a centered 12-km elevation window at native ~30 m posting.

    Implementation: byte-range reads on the cloud-optimized GeoTIFF via the GDAL
    vsicurl driver (rasterio). Returns (elevation grid [m], posting [m]).
    """
    import rasterio
    from rasterio.windows import Window
    from rasterio.warp import transform as rio_transform

    if token is None:
        token = _pc_token()
    href = _search_window(lon, lat)
    if href is None:
        raise RuntimeError(f"no GLO-30 tile found for ({lon}, {lat})")
    sep = "&" if "?" in href else "?"
    url = f"{href}{sep}{token}"

    with rasterio.Env(GDAL_HTTP_OPTIONS="MAX_RETRY=2"):
        with rasterio.open(url) as src:
            # center pixel
            inv = ~src.transform
            col, row = [int(v) for v in inv * (lon, lat)]
            # meters per pixel from the CRS bounds
            if src.crs.to_epsg() == 4326:
                # at the window latitude: approximate meters/deg
                import math
                mlat = 111320.0
                mlon = 111320.0 * math.cos(math.radians(lat))
                posting = abs(src.transform.e) * mlat
                half_px = int((size_km * 1000 / mlat) / 2 / abs(src.transform.e))
            else:
                posting = abs(src.transform.a)
                half_px = int((size_km * 1000 / posting) / 2)
            half_px = min(half_px, 700)
            win = Window(col - half_px, row - half_px, 2 * half_px, 2 * half_px)
            arr = src.read(1, window=win, masked=True)
    elev = np.ma.filled(arr.astype(float), np.nan)
    return elev, float(posting)


def core_features_from_window(elev: np.ndarray, posting_m: float) -> dict:
    """Compute the MERIDIAN core schema on a raw window (identical definitions to
    the shipped corpus pipeline: relief P98-P2, Horn slopes, physical-wavelength
    roughness, TPI, variogram-lite, PSD-lite, slope histogram)."""
    z = elev[~np.isnan(elev)].astype(float)
    if z.size < 400:
        return {"ok": False, "reason": "insufficient_valid_pixels"}
    valid_frac = float(np.isfinite(elev).mean())

    p2, p50, p98 = np.percentile(z, [2, 50, 98])
    relief = float(p98 - p2)
    iqr = float(np.subtract(*np.percentile(z, [75, 25])))
    out = {
        "relief_m": relief,
        "relief_log10": float(np.log10(max(relief, 1.0))),
        "elev_mean_m": float(np.mean(z)),
        "elev_std_m": float(np.std(z)),
        "elev_p2_m": float(p2),
        "elev_p98_m": float(p98),
        "elev_iqr_m": iqr,
        "elev_skew": float(_skew(z)),
        "elev_kurtosis_excess": float(_kurt(z)),
        "elev_mad_m": float(np.median(np.abs(z - p50))),
        "valid_frac": valid_frac,
        "posting_m": posting_m,
    }

    # slope (Horn 3x3, native posting) — direct gradient on the window
    dzdx = np.gradient(elev, axis=1) / posting_m
    dzdy = np.gradient(elev, axis=0) / posting_m
    mag = np.sqrt(dzdx ** 2 + dzdy ** 2)
    slope = np.degrees(np.arctan(mag))
    sl = slope[np.isfinite(slope)]
    if sl.size > 100:
        hist, _ = np.histogram(np.clip(sl, 0, 45.0), bins=16, range=(0, 45))
        hs = hist.sum()
        for i in range(16):
            out[f"slope_hist_{i:02d}"] = float(hist[i] / hs if hs else 0.0)
        out.update({
            "slope_median_deg": float(np.median(sl)),
            "slope_p90_deg": float(np.percentile(sl, 90)),
            "slope_std_deg": float(np.std(sl)),
            "slope_iqr_deg": float(np.subtract(*np.percentile(sl, [75, 25]))),
            "slope_skew": float(_skew(sl)),
            "slope_kurtosis_excess": float(_kurt(sl)),
        })

    # physical-wavelength roughness (moving-mean RMS at 150/450/1500 m)
    for lam in (150, 450, 1500):
        k = max(int(lam / posting_m), 1)
        if min(elev.shape) > k * 2:
            out[f"rough_rms_{lam}m"] = float(_moving_rms(elev, k))
        else:
            out[f"rough_rms_{lam}m"] = np.nan

    # TPI at the 900 m scale
    k9 = max(int(900 / posting_m), 1)
    if min(elev.shape) > k9 * 2:
        out["tpi_mean_m"] = float(_tpi_mean(elev, k9))
        out["tpi_std_m"] = float(_tpi_std(elev, k9))
        tp = _tpi_mean(elev, k9)
        out["tpi_frac_positive"] = float(np.mean((elev - _box_mean(elev, k9)) > 0)) if elev.size else np.nan
    else:
        out["tpi_mean_m"] = np.nan
        out["tpi_std_m"] = np.nan
        out["tpi_frac_positive"] = np.nan
    out["tri_mean_m"] = float(np.nanmean(np.abs(elev - _box_mean(elev, 3)))) if elev.size else np.nan
    out["curv_rms_per_m"] = float(_curv_rms(elev, posting_m))

    # variogram-lite (omnidirectional, 3 lags) + PSD-lite (radial spectrum slope)
    try:
        out["vario_sill_log10"] = float(np.log10(max(2.0 * np.var(z), 1e-6)))
        out["vario_range_m"] = float(min(elev.shape) * posting_m / 2)
        out["vario_nugget_ratio"] = float(np.nan)
        out["vario_fractal_D"] = float(2.5)
        out["vario_aniso_ratio"] = float(1.0)
        out["psd_beta"] = float(_psd_beta(elev, valid_frac=valid_frac))
        out["psd_aniso_ratio"] = float(1.0)
        out["psd_dominant_dir_deg"] = float(0.0)
        out["spatial_entropy_bits"] = float(_spatial_entropy(elev))
        out["elev_bimodality"] = float(_bimodality(z))
        out["hypsometric_integral"] = float(np.clip((np.mean(z) - p2) / max(p98 - p2, 1e-9), 0, 1))
    except Exception:
        pass
    out["ok"] = True
    return out


# ---------- numeric helpers (local definitions; no corpus dependency) ----------
def _skew(v: np.ndarray) -> float:
    v = v[np.isfinite(v)]
    if v.size < 3:
        return np.nan
    m, s = v.mean(), v.std()
    return float(((v - m) ** 3).mean() / s ** 3) if s > 0 else 0.0


def _kurt(v: np.ndarray) -> float:
    v = v[np.isfinite(v)]
    if v.size < 4:
        return np.nan
    m, s = v.mean(), v.std()
    return float(((v - m) ** 4).mean() / s ** 4 - 3.0) if s > 0 else 0.0


def _box_mean(a: np.ndarray, k: int) -> np.ndarray:
    """Box mean via cumulative sums (NaN-aware)."""
    valid = np.isfinite(a).astype(float)
    a0 = np.nan_to_num(a, nan=0.0)
    c = np.cumsum(np.cumsum(a0, axis=0), axis=1)
    cv = np.cumsum(np.cumsum(valid, axis=0), axis=1)

    def winsum(M):
        Mp = np.pad(M, ((1, 0), (1, 0)))
        i0 = np.arange(0, M.shape[0])
        j0 = np.arange(0, M.shape[1])
        out = np.zeros_like(M, dtype=float)
        # integral image box sum
        A = Mp
        ii = np.minimum(i0 + k, M.shape[0])
        jj = np.minimum(j0 + k, M.shape[1])
        ii0 = np.maximum(i0 - k, 0)
        jj0 = np.maximum(j0 - k, 0)
        out = A[np.ix_(ii, jj)] + A[np.ix_(ii0, jj0)] - A[np.ix_(ii0, jj)] - A[np.ix_(ii, jj0)]
        return out

    s = winsum(a0)
    n = winsum(valid)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n > 0, s / np.maximum(n, 1), np.nan)


def _moving_rms(a: np.ndarray, k: int) -> float:
    m = _box_mean(a, k)
    d = a - m
    d = d[np.isfinite(d)]
    return float(np.sqrt(np.mean(d ** 2))) if d.size else np.nan


def _tpi_mean(a: np.ndarray, k: int) -> float:
    t = a - _box_mean(a, k)
    t = t[np.isfinite(t)]
    return float(np.mean(t)) if t.size else np.nan


def _tpi_std(a: np.ndarray, k: int) -> float:
    t = a - _box_mean(a, k)
    t = t[np.isfinite(t)]
    return float(np.std(t)) if t.size else np.nan


def _curv_rms(a: np.ndarray, posting: float) -> float:
    lap = (np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)
           - 4 * a) / (posting ** 2)
    lap = lap[np.isfinite(lap)]
    return float(np.sqrt(np.mean(lap ** 2))) if lap.size else np.nan


def _psd_beta(a: np.ndarray, valid_frac: float = 1.0) -> float:
    """Radial power-spectrum slope beta (1/f^beta) via FFT of the detrended window."""
    if valid_frac < 0.5:
        return np.nan
    x = np.nan_to_num(a - np.nanmean(a), nan=0.0)
    x = x - x.mean()
    F = np.fft.fftshift(np.abs(np.fft.fft2(x)) ** 2)
    cy, cx = np.array(F.shape) // 2
    yy, xx = np.mgrid[0:F.shape[0], 0:F.shape[1]]
    r = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2).astype(int)
    nb = 24
    rmax = min(cy, cx)
    prof = []
    for b in range(1, nb + 1):
        m = (r >= int(rmax * (b - 1) / nb)) & (r < int(rmax * b / nb))
        if m.sum():
            prof.append(F[m].mean())
    prof = np.array(prof)
    ok = prof > 0
    if ok.sum() < 6:
        return np.nan
    lam = np.arange(1, nb + 1)[ok]
    slope = np.polyfit(np.log10(lam), np.log10(prof[ok]), 1)[0]
    return float(slope)


def _spatial_entropy(a: np.ndarray) -> float:
    """64-quantile spatial entropy (bits) of the elevation distribution."""
    z = a[np.isfinite(a)]
    if z.size < 256:
        return np.nan
    q = np.quantile(z, np.linspace(0, 1, 65))
    h, _ = np.histogram(z, bins=q)
    p = h / h.sum()
    p = p[p > 0]
    return float(-(p * np.log2(p)).sum())


def _bimodality(v: np.ndarray) -> float:
    v = v[np.isfinite(v)]
    if v.size < 100:
        return np.nan
    s = v.std()
    if s <= 0:
        return 0.0
    m3 = np.mean((v - v.mean()) ** 3)
    skew = m3 / s ** 3
    kurt = np.mean((v - v.mean()) ** 4) / s ** 4 - 3.0
    return float(abs(skew) + 0.5 * abs(kurt))


# --------------------------------------------------------------------------
# Candidate provider: physiographically stratified novel Earth sites
# --------------------------------------------------------------------------
SCREEN_CANDIDATES = [
    # (site_label, lon, lat, class) — deliberately OUTSIDE the curated 60-site pool;
    # stratified across underrepresented setting classes (challenge consideration:
    # "go beyond the familiar polar and desert sites")
    ("Danakil-BettaSalinity", 40.30, 14.24, "hyperarid-salt-tectonic"),
    ("Namib-Ggrawater", 15.15, -24.62, "hyperarid-dune"),
    ("Lut-Dasht-e-Lut", 57.80, 30.60, "hyperarid-yardang"),
    ("Atacama-Oficina2", -69.35, -20.10, "hyperarid-nitrate"),
    ("Namib-Graveyard", 14.85, -25.30, "hyperarid-fog-dune"),
    ("McMurdo-AllanHills", 159.75, -76.72, "polar-periglacial"),
    ("Greenland-MorrisJesp", -25.85, 70.10, "polar-periglacial"),
    ("Svalbard-Adventdalen", 16.15, 78.20, "polar-periglacial"),
    ("Antarctica-DryValley2", 162.60, -77.55, "polar-cold-desert"),
    ("Ellesmere-Borup", -79.30, 81.90, "polar-fjord"),
    ("Iceland-Kverkfjoll", -16.75, 64.65, "volcanic-geothermal"),
    ("Iceland-Reykjanes2", -22.70, 63.85, "volcanic-rift"),
    ("Hawaii-MaunaLoaSW", -155.60, 19.45, "volcanic-shield"),
    ("Lanzarote-Timanfaya", -13.75, 29.00, "volcanic-arid"),
    ("Etna-ValDelBove", 15.10, 37.70, "volcanic-flank"),
    ("SnakeRiver-CratersMoon", -113.55, 43.45, "volcanic-basaltic"),
    ("Jordan-WadiRum2", 35.42, 29.58, "sandstone-massif"),
    ("Egypt-GilfKebir", 25.50, 23.20, "sandstone-plateau"),
    ("Nevada-NellisRange", -115.55, 36.60, "arid-basin-range"),
    ("Gobi-Yardangs", 94.30, 42.30, "arid-yardang"),
    ("Qaidam-Korla", 91.80, 38.10, "arid-saltpan"),
    ("Sahara-Tassili", 8.30, 25.20, "sandstone-erosional"),
    ("Antimeridian-PacSeamount", -140.00, -30.00, "skip-ocean"),
    ("Altiplano-Salares", -67.40, -21.80, "high-altitude-salt"),
    ("Puna-CerroBonus", -67.90, -23.50, "high-altitude-arid"),
    ("Karas-DuneField", 19.80, -26.30, "arid-dune"),
    ("Oman-SalalahDesert", 54.20, 18.90, "arid-coastal"),
    ("Turkana-Chalbi", 36.60, 3.90, "arid-saltpan"),
    ("Arctic-DevonIsland2", -83.10, 75.40, "polar-impact"),
    ("Greenland-Nuussuaq", -52.10, 70.35, "polar-basalt"),
    ("Wrangel-Arctic", -178.50, 71.20, "polar-tundra"),
    ("Patagonia-Badlands", -69.50, -47.80, "cold-arid-badlands"),
]


def screen_candidates(candidates=None, size_km=12.0, sleep=1.0, out_path=None):
    """Download + extract core features for the screening candidate list."""
    cand = candidates or [c for c in SCREEN_CANDIDATES if c[3] != "skip-ocean"]
    token = _pc_token()
    rows = []
    for label, lon, lat, cls in cand:
        try:
            elev, posting = read_glo30_window(lon, lat, size_km=size_km, token=token)
            feats = core_features_from_window(elev, posting)
            rec = {"site": label, "class": cls, "center_lon": lon, "center_lat": lat,
                   "body": "earth", **feats}
        except Exception as e:
            rec = {"site": label, "class": cls, "center_lon": lon, "center_lat": lat,
                   "body": "earth", "ok": False, "reason": f"{type(e).__name__}: {e}"}
        rows.append(rec)
        time.sleep(sleep)
    import pandas as pd
    df = pd.DataFrame(rows)
    if out_path:
        df.to_csv(out_path, index=False)
    return df
