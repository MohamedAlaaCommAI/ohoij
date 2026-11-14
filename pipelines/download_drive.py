"""Robust prioritized downloader for the Tier-1 competition data-release Drive folder.

Downloads files in priority order with retries + backoff to survive Google rate limits.

Usage:
    python download_drive.py --manifest drive_manifest.json --out ./drive_raw --priority P1

Priority groups (path-extension based):
    P0 = .pdf, .py, .md, .txt, LICENSE
    P1 = .json, .csv, .lbl, .sha256, .md5
    P2 = .zip, .part1..part7
    P3 = .tif (rasters)

Requires: gdown (pip install gdown). Interruptible and resumable: completed file
IDs are recorded in a state JSON next to the manifest, so re-running skips them.
"""
import argparse
import json
import time
from pathlib import Path

GROUPS = {
    "P0": lambda p: p.endswith((".pdf", ".py", ".md", ".txt", "LICENSE")),
    "P1": lambda p: p.endswith((".json", ".csv", ".lbl", ".sha256", ".md5")),
    "P2": lambda p: p.endswith((".zip", ".part1", ".part2", ".part3", ".part4",
                                ".part5", ".part6", ".part7")),
    "P3": lambda p: p.endswith(".tif"),
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", required=True, help="manifest JSON (see enumerate_drive.py)")
    ap.add_argument("--out", default="./drive_raw", help="output root for downloaded files")
    ap.add_argument("--priority", default="P1", choices=list(GROUPS))
    args = ap.parse_args()

    import gdown

    manifest = Path(args.manifest)
    out_base = Path(args.out)
    state_p = manifest.parent / "download_state.json"
    done = set()
    if state_p.exists():
        done = set(json.loads(state_p.read_text()))

    records = [r for r in json.loads(manifest.read_text())
               if GROUPS[args.priority](r["path"])]
    print(f"{args.priority}: {len(records)} files ({len([r for r in records if r['id'] in done])} already done)")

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
    for rec_id, rel, good, size in (fetch(r) for r in records if r["id"] not in done):
        ok += good
        print(("OK  " if good else "FAIL") + " " + rel + (f" ({size} B)" if good else ""))
        if good:
            done.add(rec_id)
            state_p.write_text(json.dumps(sorted(done)))
    print(f"DONE {ok}/{len(records)}")


if __name__ == "__main__":
    main()
