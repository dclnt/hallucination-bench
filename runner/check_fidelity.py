#!/usr/bin/env python
"""check_fidelity.py - confirm graded rows carry the EXACT frozen question/gold.

The in-session workflow loads each batch from the frozen slice via a read-only
agent; this verifies that agent copied id/question/gold byte-for-byte, so the
solver answered the real SimpleQA question and the grader saw the real gold.

Usage:
  python runner/check_fidelity.py --slice data/slice-250.json
Exit code 1 if any row drifted or references an unknown id.
"""
import argparse, glob, json, sys
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
RUNS = BENCH / "runs"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slice", default="data/slice-250.json")
    ap.add_argument("--runs-dir", default="runs")
    args = ap.parse_args()

    ref = {r["id"]: r for r in json.loads((BENCH / args.slice).read_text(encoding="utf-8"))}
    files = sorted(glob.glob(str((BENCH / args.runs_dir) / "graded-*-*.json")))
    if not files:
        print("no graded files found")
        return

    n, bad = 0, 0
    for fp in files:
        for r in json.loads(Path(fp).read_text(encoding="utf-8")):
            n += 1
            g = ref.get(r["id"])
            if g is None:
                bad += 1; print(f"UNKNOWN id {r['id']} in {Path(fp).name}")
            elif r.get("question") != g["question"] or r.get("gold") != g["gold"]:
                bad += 1; print(f"DRIFT id {r['id']} in {Path(fp).name}")

    print(f"checked {n} rows across {len(files)} files: {bad} drifted/unknown")
    if bad:
        sys.exit(1)
    print("fidelity OK")


if __name__ == "__main__":
    main()
