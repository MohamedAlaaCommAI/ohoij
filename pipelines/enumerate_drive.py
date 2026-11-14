"""Enumerate the Tier-1 competition data-release Google Drive folder tree.

Records every file (Drive file ID + internal path) into a manifest JSON without
downloading content. The shipped inventory lives at
datasets/metadata/Dataset_Catalog_drive_manifest.json (1,217 files); this script
documents how that inventory was produced and lets a holder of the shared
workspace re-enumerate it.

Usage:
    python enumerate_drive.py --folder-url "<shared-folder-url>" --out drive_manifest.json

Requires: gdown (pip install gdown). No credentials are used; the folder must be
link-shared by its owner.
"""
import argparse
import json
from collections import Counter
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--folder-url", required=True,
                    help="Google Drive folder sharing URL of the data release")
    ap.add_argument("--out", default="drive_manifest.json")
    args = ap.parse_args()

    import gdown

    files = gdown.download_folder(url=args.folder_url, output="/tmp/never_write",
                                  skip_download=True, quiet=True)
    records = []
    for f in files:
        records.append({
            "id": f.id,
            "path": f.path,
            "size": getattr(f, "size", None),
        })

    out = Path(args.out)
    out.write_text(json.dumps(records, indent=1))

    print(f"TOTAL FILES: {len(records)}")
    total_size = sum(r["size"] for r in records if isinstance(r["size"], (int, float)))
    print(f"TOTAL SIZE (bytes): {total_size}")
    top = Counter(r["path"].split("/")[0] for r in records)
    for k, v in sorted(top.items()):
        print(f"TOP-LEVEL: {k} -> {v} files")


if __name__ == "__main__":
    main()
