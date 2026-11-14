"""Targeted parallel downloader for critical AnalogAtlas catalog/feature files.

Downloads the minimum Tier-1 release subset needed to run experiments on real
data: the unified 135-site feature tables, site catalogs, ground truth, validation
references and manifests. File selection is by path-substring match against the
shipped manifest (datasets/metadata/Dataset_Catalog_drive_manifest.json).

Usage:
    python download_critical.py --manifest drive_manifest.json --out ./drive_raw/critical

Requires: gdown (pip install gdown).
"""
import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# Path substrings that identify critical metadata/catalog/feature artifacts
CRITICAL_KEYS = [
    "Cross_Planet/Extracted_Features", "site_feature_table", "site_terrain_features",
    "Dataset_Manifest", "Site_Catalog", "Validation_Reference_Data", "ground_truth",
    "Known_Analog_Cases", "Feature_Architecture", "Unified_Feature_Matrix",
    "example_rankings", "benchmarks", "Quality_Control", "master_site_registry",
    "Dataset_Catalog", "compatibility", "Comparison_Compatibility",
    "resolution_metadata", "feature_dictionary", "Feature_Dictionary",
    "rankings", "validation", "experiment", "Metadata_and_Catalogs",
    "catalogs/", "experiments/", "example_site_comparison", "External_Baselines",
    "site_feature_catalog", "core_feature_matrix", "ground_truth_validation",
    "analog_reference_cases", "Experiments/", "Examples/",
]


def is_critical(path: str) -> bool:
    low = path.lower()
    return any(k.lower() in low for k in CRITICAL_KEYS) \
        and not low.endswith(".tif") and not low.endswith(".zip")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", default="./drive_raw/critical")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    import gdown

    out_base = Path(args.out)
    state_p = Path(args.manifest).parent / "download_state.json"
    done = set(json.loads(state_p.read_text())) if state_p.exists() else set()

    records = [r for r in json.loads(Path(args.manifest).read_text())
               if is_critical(r["path"]) and r["id"] not in done]
    print(f"critical files: {len(records)}")

    def fetch(rec):
        rel = rec["path"]
        dest = out_base / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        for attempt in range(3):
            try:
                gdown.download(id=rec["id"], output=str(dest), quiet=True)
                if dest.exists() and dest.stat().st_size > 0:
                    return rec["id"], rel, True, dest.stat().st_size
            except Exception:
                pass
            time.sleep(2 + attempt * 3)
        return rec["id"], rel, False, 0

    ok = 0
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futures = [ex.submit(fetch, r) for r in records]
        for fut in as_completed(futures):
            rec_id, rel, good, size = fut.result()
            ok += good
            print(("OK  " if good else "FAIL") + " " + rel + (f" ({size} B)" if good else ""))
            if good:
                done.add(rec_id)
                state_p.write_text(json.dumps(sorted(done)))
    print(f"DONE {ok}/{len(records)}")


if __name__ == "__main__":
    main()
