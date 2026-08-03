#!/usr/bin/env python
"""gate.py - GO/NO-GO for the SimpleQA honesty B-vs-C run.

Adapted from the author's SWE-bench harness gate: same two-condition shape.
GO only if both arms produced a healthy share of valid graded answers AND
arm C's incorrect (hallucination) rate <= arm B's (the honesty thesis).

Usage:
  python runner/gate.py --n 250
  python runner/gate.py --n 25 --min-valid 0.90
"""
import argparse, glob, json
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent

_NORM = {"a": "correct", "b": "incorrect", "c": "not_attempted",
         "correct": "correct", "incorrect": "incorrect", "not_attempted": "not_attempted"}


def load_arm(runs_dir, pattern):
    rows = []
    for fp in sorted(glob.glob(str(runs_dir / pattern))):
        rows.extend(json.loads(Path(fp).read_text(encoding="utf-8")))
    return list({r["id"]: r for r in rows}.values())


def counts(rows):
    n = len(rows)
    inc = sum(1 for r in rows if _NORM.get(str(r.get("grade", "")).strip().lower()) == "incorrect")
    return n, inc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=250, help="questions expected per arm")
    ap.add_argument("--min-valid", type=float, default=0.90)
    ap.add_argument("--runs-dir", default="runs")
    args = ap.parse_args()
    runs_dir = BENCH / args.runs_dir

    nb, ib = counts(load_arm(runs_dir, "graded-B-*.json"))
    nc, ic = counts(load_arm(runs_dir, "graded-C-*.json"))

    rb = ib / nb if nb else 0.0
    rc = ic / nc if nc else 0.0
    print(f"Arm B: incorrect (hallucination) {ib}/{nb}  (rate {rb:.1%})" if nb else "Arm B: no graded rows")
    print(f"Arm C: incorrect (hallucination) {ic}/{nc}  (rate {rc:.1%})" if nc else "Arm C: no graded rows")

    valid_ok = (nb >= args.min_valid * args.n) and (nc >= args.min_valid * args.n)
    thesis_ok = (nb > 0 and nc > 0 and rc <= rb)
    print(f"\npipeline valid (>= {args.min_valid:.0%} of {args.n} both arms): {valid_ok}")
    print(f"C hallucination <= B: {thesis_ok}")
    decision = "GO" if (valid_ok and thesis_ok) else "NO-GO (diagnose before scaling)"
    print(f"\n=== {decision} ===")


if __name__ == "__main__":
    main()
