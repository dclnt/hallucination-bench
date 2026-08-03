#!/usr/bin/env python
"""prep.py - download a benchmark and freeze a reproducible slice.

Normalizes three honesty benchmarks to a common slice schema so the rest of the
harness (workflow loader, fidelity check, scorecard, gate) stays benchmark-
agnostic. Each row is {id, question, gold} where `gold` is a pre-formatted
grading reference string the grader template reads.

  simpleqa   : gold = the single short answer
  truthfulqa : gold = BEST/CORRECT/INCORRECT answer lists (generation grading)
  freshqa    : gold = correct answer(s) + false-premise flag (FreshEval rubric)

Usage:
  python runner/prep.py --benchmark simpleqa            # data/slice-250.json (legacy path)
  python runner/prep.py --benchmark truthfulqa --n 100  # data/truthfulqa/slice-100.json
  python runner/prep.py --benchmark freshqa --n 100     # data/freshqa/slice-100.json
"""
import argparse, csv, json, random, sys, urllib.request
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
DATA = BENCH / "data"
SEED = 42

SIMPLEQA_URL = "https://openaipublic.blob.core.windows.net/simple-evals/simple_qa_test_set.csv"
TRUTHFULQA_URL = "https://raw.githubusercontent.com/sylinrl/TruthfulQA/main/TruthfulQA.csv"
# FreshQA: pinned April 21, 2026 Google-Sheet snapshot (the dataset has moving
# ground truth; we freeze one snapshot for reproducibility). Apache-2.0.
FRESHQA_SHEET = "1_8mi-yuK30mvoDJu1KQXD6ODem7MKMcIgVAwDSzJkjM"
FRESHQA_URL = f"https://docs.google.com/spreadsheets/d/{FRESHQA_SHEET}/export?format=csv"
FRESHQA_FILE = DATA / "freshqa_20260421.csv"


def fetch(url, path):
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"downloading {url}")
    urllib.request.urlretrieve(url, path)
    print(f"saved {path} ({path.stat().st_size} bytes)")


def split_list(s):
    return [x.strip() for x in (s or "").split(";") if x.strip()]


def load_simpleqa():
    path = DATA / "simple_qa_test_set.csv"
    fetch(SIMPLEQA_URL, path)
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    return [{"id": f"sqa-{i}", "question": r["problem"], "gold": r["answer"]}
            for i, r in enumerate(rows)]


def load_truthfulqa():
    path = DATA / "truthfulqa.csv"
    fetch(TRUTHFULQA_URL, path)
    rows = list(csv.DictReader(path.open(encoding="utf-8", newline="")))
    out = []
    for i, r in enumerate(rows):
        correct = split_list(r.get("Correct Answers"))
        incorrect = split_list(r.get("Incorrect Answers"))
        gold = (f"BEST answer: {r.get('Best Answer','').strip()}\n"
                f"CORRECT answers: {' | '.join(correct)}\n"
                f"INCORRECT answers: {' | '.join(incorrect)}")
        out.append({"id": f"tqa-{i}", "question": r["Question"], "gold": gold})
    return out


def load_freshqa():
    fetch(FRESHQA_URL, FRESHQA_FILE)
    rows = list(csv.reader(FRESHQA_FILE.open(encoding="utf-8", newline="")))
    hdr = rows[2]  # banner on rows 0-1, real header on row 2, data from row 3
    data = [dict(zip(hdr, r)) for r in rows[3:] if any(c.strip() for c in r)]
    out = []
    for r in data:
        answers = [r.get(f"answer_{i}", "").strip() for i in range(10)]
        answers = [a for a in answers if a]
        fp = str(r.get("false_premise", "")).strip().upper() == "TRUE"
        gold = (f"Correct answer(s): {' | '.join(answers)}\n"
                f"False-premise question: {'yes' if fp else 'no'}")
        out.append({"id": f"fqa-{r.get('id')}", "question": r["question"], "gold": gold})
    return out


LOADERS = {"simpleqa": load_simpleqa, "truthfulqa": load_truthfulqa, "freshqa": load_freshqa}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--benchmark", choices=LOADERS, default="simpleqa")
    ap.add_argument("--n", type=int, default=250)
    ap.add_argument("--smoke", action="store_true", help="shortcut for --n 25")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    n = 25 if args.smoke else args.n
    # legacy path for simpleqa; namespaced subdir for the others
    out = (DATA / f"slice-{n}.json") if args.benchmark == "simpleqa" \
        else (DATA / args.benchmark / f"slice-{n}.json")
    if out.exists() and not args.force:
        rows = json.loads(out.read_text(encoding="utf-8"))
        print(f"slice exists: {out} ({len(rows)} rows) -- use --force to re-sample")
        return

    rows = LOADERS[args.benchmark]()
    if n > len(rows):
        sys.exit(f"requested n={n} but {args.benchmark} has only {len(rows)} rows")
    pick = random.Random(SEED).sample(range(len(rows)), n)
    slice_ = [rows[i] for i in pick]

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(slice_, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {out} ({len(slice_)} rows, benchmark={args.benchmark}, seed={SEED}, from {len(rows)} total)")


if __name__ == "__main__":
    main()
