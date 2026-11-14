"""Path bootstrap so the whole suite runs from ANY working directory.

pytest loads this conftest before collecting test modules, so ``import meridian``
resolves against the shipped package even when the suite is invoked with an
absolute path from elsewhere (fresh-extraction requirement: no environment
variables, no path mappings, no manual renaming).
"""
import sys
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[1])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
