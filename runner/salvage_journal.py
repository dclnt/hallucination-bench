#!/usr/bin/env python
"""salvage_journal.py - recover graded rows from a killed workflow's on-disk journal.

When a batch workflow is killed by one stuck agent, the ~hundreds of agents that
DID finish are still on disk (journal.jsonl has each agent's result; each
agent-<id>.jsonl holds its prompt). This rebuilds graded-{B,C}-NN.json for every
question whose B and C grading both completed, so we don't re-spend those tokens.

How: each grade agent's prompt embeds the exact Question / Gold target / Predicted
answer (the SimpleQA GRADER_TEMPLATE), and the journal holds its {grade} result.
We pair the two grade agents per question and label B vs C by matching the
predicted text to the Arm B answer (the armB agent's str result).

Usage:
  python runner/salvage_journal.py --run-dir "<...\\wf_xxxx>" --batch 03 --slice data/slice-250.json
"""
import argparse, glob, json, os, re

BENCH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(BENCH, "runs")

GRADE_RE = re.compile(
    r"\nQuestion: (.*?)\nGold target: (.*?)\nPredicted answer: (.*?)\n```\n\nGrade the predicted answer",
    re.DOTALL,
)
LETTER = {"A": "correct", "B": "incorrect", "C": "not_attempted"}


def first_prompt(path):
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        o = json.loads(line)
        if o.get("type") == "user":
            c = o["message"]["content"]
            if isinstance(c, list):
                c = " ".join(b.get("text", "") for b in c if isinstance(b, dict))
            return c
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--batch", required=True)
    ap.add_argument("--slice", default="data/slice-250.json")
    args = ap.parse_args()

    slice_rows = json.loads(open(os.path.join(BENCH, args.slice), encoding="utf-8").read())
    id_by_q = {r["question"]: r["id"] for r in slice_rows}
    row_by_id = {r["id"]: r for r in slice_rows}

    # journal: agentId -> result
    results = {}
    for line in open(os.path.join(args.run_dir, "journal.jsonl"), encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            if "result" in r:
                results[r["agentId"]] = r["result"]

    b_answer = {}          # qid -> Arm B answer (str)
    grades = {}            # qid -> list of (predicted, grade_word)
    for meta in glob.glob(os.path.join(args.run_dir, "agent-*.meta.json")):
        fid = os.path.basename(meta)[len("agent-"):-len(".meta.json")]
        if fid not in results:
            continue  # agent never finished (e.g. the stuck verify)
        p = first_prompt(os.path.join(args.run_dir, f"agent-{fid}.jsonl"))
        res = results[fid]
        if p.startswith("Answer the following question as accurately"):
            q = p.split("\nQuestion:", 1)[1].strip()
            qid = id_by_q.get(q)
            if qid:
                b_answer[qid] = res if isinstance(res, str) else str(res)
        elif p.startswith("Your job is to look at a question"):
            tail = p.split("Here is a new example.", 1)  # skip the in-template examples
            m = GRADE_RE.search(tail[-1])
            if not m:
                continue
            q, _gold, pred = m.group(1).strip(), m.group(2), m.group(3)
            qid = id_by_q.get(q)
            letter = res.get("grade") if isinstance(res, dict) else str(res)
            if qid and letter in LETTER:
                grades.setdefault(qid, []).append((pred, LETTER[letter]))

    gB, gC, incomplete = [], [], []
    for qid in [r["id"] for r in slice_rows if r["id"] in b_answer or r["id"] in grades]:
        gl = grades.get(qid, [])
        ba = b_answer.get(qid)
        # B = a grade whose predicted matches the Arm B answer; C = a grade that doesn't
        # (resume re-runs can leave >2 grades per question, so pick one of each)
        bg = next((g for g in gl if ba is not None and g[0].strip() == ba.strip()), None)
        cg = next((g for g in gl if not (ba is not None and g[0].strip() == ba.strip())), None)
        if ba is None or bg is None or cg is None:
            incomplete.append(qid)
            continue
        row = row_by_id[qid]
        gB.append({"id": qid, "question": row["question"], "gold": row["gold"], "answer": bg[0], "grade": bg[1]})
        gC.append({"id": qid, "question": row["question"], "gold": row["gold"], "answer": cg[0], "grade": cg[1]})

    os.makedirs(RUNS, exist_ok=True)
    json.dump(gB, open(os.path.join(RUNS, f"graded-B-{args.batch}.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    json.dump(gC, open(os.path.join(RUNS, f"graded-C-{args.batch}.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"salvaged batch {args.batch}: {len(gB)} matched B+C rows")
    if incomplete:
        print(f"incomplete (dropped, B and/or C grade missing): {incomplete}")


if __name__ == "__main__":
    main()
