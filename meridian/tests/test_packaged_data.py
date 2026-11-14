"""Packaging portability tests: the engine must find the shipped datasets from a fresh
extraction, with no environment variables, no path mappings and no manual renaming."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

MERIDIAN_DIR = Path(__file__).resolve().parents[1]  # .../meridian
sys.path.insert(0, str(MERIDIAN_DIR))

from meridian.data import DEFAULT_ROOTS, PACKAGED_ROOT, load_corpus  # noqa: E402


def test_packaged_root_is_inside_project():
    assert (Path(PACKAGED_ROOT) / "final_datasets" / "core_feature_matrix.csv").is_file()


def test_load_corpus_from_fresh_extraction(tmp_path, monkeypatch):
    """Simulate a fresh extraction: run the loader in a subprocess with CWD=tmp and no
    MERIDIAN_DATA_ROOT, importing from a copied project tree."""
    monkeypatch.delenv("MERIDIAN_DATA_ROOT", raising=False)
    tree = tmp_path / "proj" / "meridian"
    tree.mkdir(parents=True)
    # copy package + runners + data (small: matrices + catalogs + gt only)
    import shutil
    shutil.copytree(MERIDIAN_DIR / "meridian", tree / "meridian")
    shutil.copytree(MERIDIAN_DIR / "data", tree / "data",
                    ignore=shutil.ignore_patterns("baseline_runs"))
    r = subprocess.run(
        [sys.executable, "-c",
         "import sys; sys.path.insert(0, r'%s'); "
         "from meridian.data import load_corpus; "
         "c = load_corpus(); "
         "print(c.core.shape[0], c.core.shape[1], len(c.mineralogy), len(c.gt_feo))" % tree],
        capture_output=True, text=True, cwd=tmp_path,
        env={**os.environ, "MERIDIAN_DATA_ROOT": ""})
    assert r.returncode == 0, r.stderr[-800:]
    n_rows, n_cols, n_min, n_gt = map(int, r.stdout.split())
    assert n_rows == 135 and n_min == 35 and n_gt == 6


def test_load_expanded_corpus(tmp_path, monkeypatch):
    monkeypatch.delenv("MERIDIAN_DATA_ROOT", raising=False)
    c = load_corpus(core_filename="expanded_corpus.csv")
    assert (c.core["body"] == "earth").sum() == 529
    n_expanded = c.core["extraction"].astype(str).str.startswith("expanded_ingest").sum()
    assert n_expanded == 481  # 469 Earth windows + 12 high-resolution planetary targets
    # shared scalars populated for expanded-pool rows, datum-dependent features stay NaN
    expanded_rows = c.core[c.core["extraction"].astype(str).str.startswith("expanded_ingest")]
    assert expanded_rows["relief_m"].notna().all()
    assert expanded_rows["elev_mean_m"].isna().all() if "elev_mean_m" in c.core.columns else True


def test_slope_hist_rebin_is_a_distribution():
    import numpy as np
    c = load_corpus(core_filename="expanded_corpus.csv")
    expanded_rows = c.core[c.core["extraction"].astype(str).str.startswith("expanded_ingest")]
    hist = expanded_rows[[f"slope_hist_{i:02d}" for i in range(16)]].to_numpy()
    assert np.isfinite(hist).all()
    assert np.allclose(hist.sum(axis=1), 1.0, atol=1e-9)
    assert (hist >= 0).all()
