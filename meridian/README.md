# MERIDIAN — Unified Analog Discovery Engine (v1.0.0)

## Install
```
pip install -r ../requirements.txt   # numpy pandas scipy scikit-learn pytest
```
## Quick start
```python
from meridian.config import Config
from meridian.data import load_corpus
from meridian.engine import MeridianEngine, prepare_target

corpus = load_corpus()  # resolves the packaged meridian/data/ from any CWD
eng = MeridianEngine(corpus, Config()).fit_pool()          # freeze pool state (leakage contract)
t = prepare_target(corpus, "L018")                          # Mons Mouton
tab = eng.rank(t)                                           # full 5-channel ranking
cons = eng.consensus_rank(t)                                # Agreement Navigator
exp = eng.explain_pair(t, "E056")                           # per-pair explanation
```
## Experiments
```
python runners/run_experiments.py --out runs        # full suite E1–E6 (~100 s)
python -m pytest tests/ -q                          # 22 tests (17 contract + 4 packaging + 1 equivalence)
```
Data root resolution: set MERIDIAN_DATA_ROOT or place the Final_Integrated_Dataset CSVs
(core_feature_matrix.csv, supplementary_feature_matrix.csv) where load_corpus() can find them
(see meridian/data.py DEFAULT_ROOTS). Domain catalogs are auto-discovered.
Determinism: seed 20261114; the core geometry and the jackknife posterior carry no RNG.
