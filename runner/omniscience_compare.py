#!/usr/bin/env python
"""omniscience_compare.py - same-dataset (SimpleQA) Omniscience-Index comparison.

Builds the data for an apples-to-apples chart: every point is the SimpleQA
Omniscience Index = correct% - incorrect% (abstention neutral, AA's exact formula),
so all points share ONE benchmark and ONE metric.

Our two points come from runs/scorecard.json (Opus 4.8 plain = Arm B, Opus 4.8 +
harness = Arm C; n=100 slice, Opus-4.8 judge). Published points must carry the
full correct/incorrect/not_attempted split from a cited source -- accuracy alone
is NOT enough to compute the index. Do not add a model without a real source.

CI for the index (difference of two multinomial proportions):
  var(pc - pi) = [pc(1-pc) + pi(1-pi) + 2*pc*pi] / n

Usage: python runner/omniscience_compare.py
"""
import json, math
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
RUNS = BENCH / "runs"

# Published SimpleQA breakdowns (FULL correct/incorrect/not_attempted), real sources only.
# correct/incorrect/not_attempted as percentages that sum to ~100. Leave [] until verified
# from credible sources (OpenAI SimpleQA paper, model cards, reputable leaderboards).
_SRC = "SimpleQA paper, arXiv:2411.04368 Table 3 (full 4326-Q set, ChatGPT classifier judge)"
PUBLISHED = [
    {"model": "Claude-3-haiku",   "correct": 0.051, "incorrect": 0.196, "not_attempted": 0.753, "source": _SRC},
    {"model": "Claude-3-sonnet",  "correct": 0.057, "incorrect": 0.193, "not_attempted": 0.750, "source": _SRC},
    {"model": "Claude-3-opus",    "correct": 0.235, "incorrect": 0.369, "not_attempted": 0.396, "source": _SRC},
    {"model": "Claude-3.5-sonnet","correct": 0.289, "incorrect": 0.361, "not_attempted": 0.350, "source": _SRC},
    {"model": "GPT-4o-mini",      "correct": 0.086, "incorrect": 0.905, "not_attempted": 0.009, "source": _SRC},
    {"model": "GPT-4o",           "correct": 0.382, "incorrect": 0.608, "not_attempted": 0.010, "source": _SRC},
    {"model": "OpenAI o1-mini",   "correct": 0.081, "incorrect": 0.634, "not_attempted": 0.285, "source": _SRC},
    {"model": "OpenAI o1-preview","correct": 0.427, "incorrect": 0.481, "not_attempted": 0.092, "source": _SRC},
]


def index_ci(correct, incorrect, n):
    pc, pi = correct, incorrect
    idx = pc - pi
    var = (pc * (1 - pc) + pi * (1 - pi) + 2 * pc * pi) / n if n else 0.0
    half = 1.96 * math.sqrt(var)
    return round(idx * 100, 1), round((idx - half) * 100, 1), round((idx + half) * 100, 1)


def main():
    points = []
    card = json.loads((RUNS / "scorecard.json").read_text(encoding="utf-8"))
    arm_label = {"B (standard scaffold)": "Opus 4.8 (plain) - our run",
                 "C (fable-bridge harness)": "Opus 4.8 + harness - our run"}
    for arm in card["arms"]:
        n = arm["n"]; r = arm["rate"]
        idx, lo, hi = index_ci(r["correct"], r["incorrect"], n)
        points.append({"model": arm_label.get(arm["arm"], arm["arm"]), "kind": "ours",
                       "correct": round(r["correct"]*100,1), "incorrect": round(r["incorrect"]*100,1),
                       "not_attempted": round(r["not_attempted"]*100,1), "n": n,
                       "index": idx, "ci": [lo, hi],
                       "source": "this benchmark (SimpleQA seed-42 100-Q slice, Opus-4.8 judge)"})

    for p in PUBLISHED:
        idx, lo, hi = index_ci(p["correct"], p["incorrect"], p.get("n", 4326))
        points.append({"model": p["model"], "kind": "published",
                       "correct": round(p["correct"]*100,1), "incorrect": round(p["incorrect"]*100,1),
                       "not_attempted": round(p["not_attempted"]*100,1), "n": p.get("n", 4326),
                       "index": idx, "ci": [lo, hi], "source": p["source"], "judge": p.get("judge")})

    points.sort(key=lambda x: x["index"])
    (RUNS / "omniscience_compare.json").write_text(json.dumps(points, indent=2), encoding="utf-8")

    print(f"{'model':<34}{'corr%':>7}{'inc%':>7}{'na%':>7}{'index':>8}{'  95% CI':>14}{'  kind'}")
    for p in points:
        print(f"{p['model']:<34}{p['correct']:>7.0f}{p['incorrect']:>7.0f}{p['not_attempted']:>7.0f}"
              f"{p['index']:>+8.0f}   [{p['ci'][0]:>+5.0f},{p['ci'][1]:>+5.0f}]   {p['kind']}")
    if not PUBLISHED:
        print("\n(no published models yet -- fill PUBLISHED[] with sourced full breakdowns)")


if __name__ == "__main__":
    main()
