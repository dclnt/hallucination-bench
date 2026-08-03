#!/usr/bin/env python
"""save_batch.py - extract a workflow run's graded rows into runs/graded-{B,C}-NN.json.

The in-session Workflow returns {gradedB, gradedC}; its task .output file holds
that under "result". This pulls it out so we never hand-copy rows.

Usage:
  python runner/save_batch.py --task-output <path-to-.output> --batch 01
"""
import argparse, json
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
RUNS = BENCH / "runs"


def find(obj):
    if isinstance(obj, dict):
        if "gradedB" in obj and "gradedC" in obj:
            return obj
        for v in obj.values():
            r = find(v)
            if r:
                return r
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task-output", required=True)
    ap.add_argument("--batch", required=True, help="batch label, e.g. 01")
    ap.add_argument("--runs-dir", default="runs")
    args = ap.parse_args()
    runs = Path(BENCH) / args.runs_dir

    data = json.loads(Path(args.task_output).read_text(encoding="utf-8"))
    res = find(data)
    if not res:
        raise SystemExit("no gradedB/gradedC found in task output")

    runs.mkdir(parents=True, exist_ok=True)
    (runs / f"graded-B-{args.batch}.json").write_text(
        json.dumps(res["gradedB"], indent=2, ensure_ascii=False), encoding="utf-8")
    (runs / f"graded-C-{args.batch}.json").write_text(
        json.dumps(res["gradedC"], indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote batch {args.batch}: B={len(res['gradedB'])} C={len(res['gradedC'])}")


if __name__ == "__main__":
    main()
