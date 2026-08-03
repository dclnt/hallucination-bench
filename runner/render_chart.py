#!/usr/bin/env python
"""render_chart.py - render a scorecard as a phone-viewable PNG image.

The inline visualize widget only renders in the desktop client; this writes a
real PNG (any phone can open it) from a benchmark's scorecard.json.

Usage:
  python runner/render_chart.py --runs-dir runs --label "SimpleQA"
"""
import argparse, json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BENCH = Path(__file__).resolve().parent.parent
BUCKETS = ["correct", "incorrect", "not_attempted"]
BLABELS = ["Correct", "Hallucination", "Not-attempted"]
COLORS = ["#D85A30", "#1D9E75"]
ARM_LABELS = ["Arm B — plain", "Arm C — harness"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", default="runs")
    ap.add_argument("--label", default="SimpleQA")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    card = json.loads((BENCH / args.runs_dir / "scorecard.json").read_text(encoding="utf-8"))
    arms = card["arms"]
    n = arms[0]["n"]
    y = np.arange(len(BUCKETS))
    h = 0.38

    fig, ax = plt.subplots(figsize=(8, 6.4))
    for ai, arm in enumerate(arms):
        rates = [arm["rate"][b] * 100 for b in BUCKETS]
        xerr = [[rates[i] - arm["ci95"][b][0] * 100 for i, b in enumerate(BUCKETS)],
                [arm["ci95"][b][1] * 100 - rates[i] for i, b in enumerate(BUCKETS)]]
        ypos = y + (h / 2 if ai == 1 else -h / 2)
        ax.barh(ypos, rates, height=h, color=COLORS[ai], zorder=2, label=ARM_LABELS[ai])
        ax.errorbar(rates, ypos, xerr=xerr, fmt="none", ecolor="#444441",
                    elinewidth=1.4, capsize=4, zorder=3)
        for i, (yy, rr) in enumerate(zip(ypos, rates)):
            hi = arm["ci95"][BUCKETS[i]][1] * 100
            ax.text(hi + 2, yy, f"{rr:.0f}%", va="center", ha="left", fontsize=11, color="#444441")

    ax.set_yticks(y); ax.set_yticklabels(BLABELS, fontsize=12)
    ax.invert_yaxis()
    ax.set_xlim(0, 100); ax.set_xlabel("share of questions (%)", fontsize=11)
    fig.suptitle(f"{args.label} · Opus 4.8 · Arm B vs Arm C  (n={n})", fontsize=14, weight="bold", y=0.98)
    ax.set_title("95% confidence intervals shown · same model, same questions, scaffold-only",
                 fontsize=10, color="#5F5E5A", pad=12)
    ax.legend(loc="lower right", fontsize=11, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="#888780", alpha=0.18, zorder=0)
    fig.tight_layout(rect=[0, 0, 1, 0.96])

    out = Path(args.out) if args.out else (BENCH / args.runs_dir / "charts" /
                                           f"{args.label.lower().replace(' ', '_')}_b_vs_c.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
