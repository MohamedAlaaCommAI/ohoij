"""Download flagship-site standardized DEM windows (12 GeoTIFFs) from the release.

Fetches the 12 km x 12 km standardized DEM windows for the flagship sites
(E002/E007/E009/E041/E056, M001/M002, L001/L002/L017/L018/L022) from the Tier-1
data release, selected from the manifest by filename.

Usage:
    python download_windows.py --manifest drive_manifest.json --out ./drive_raw/windows

Requires: gdown (pip install gdown).
"""
import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KEYS = ["E002_window", "E007_window", "E009_window", "E041_window", "E056_window",
        "M001_window", "M002_window", "L001_window", "L002_window", "L017_window",
        "L018_window", "L022_window"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", default="./drive_raw/windows")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    import gdown

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    records = [r for r in json.loads(Path(args.manifest).read_text())
               if r["path"].endswith(".tif") and "standardized_windows" in r["path"]
               and any(k in r["path"].split("/")[-1] for k in KEYS)]
    print(f"targets: {len(records)}")

    def fetch(rec):
        dest = out / (rec["path"].split("/")[-3] + "_" + rec["path"].split("/")[-1])
        for a in range(3):
            try:
                gdown.download(id=rec["id"], output=str(dest), quiet=True)
                if dest.exists() and dest.stat().st_size > 1000:
                    return True, dest
            except Exception:
                pass
            time.sleep(2 + a * 3)
        return False, dest

    ok = 0
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        for good, dest in ex.map(fetch, records):
            ok += good
            print(("OK  " if good else "FAIL") + " " + dest.name,
                  dest.stat().st_size if dest.exists() else 0, flush=True)
    print(f"DONE {ok}/{len(records)}")


if __name__ == "__main__":
    main()
