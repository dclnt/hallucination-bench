#!/usr/bin/env python
"""render_clean_chart.py - draw the clean rerun as one PNG image.

Reads the two clean-rerun scorecards (no tools, web search) and draws the plain
setup beside the checked setup for each, with the 95% ranges from the scorecards.

Usage:
  python runner/render_clean_chart.py
"""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BENCH = Path(__file__).resolve().parent.parent
PANELS = [("runs/clean-blocked", "No tools"), ("runs/clean-search", "Web search allowed")]
BUCKETS = ["correct", "incorrect", "not_attempted"]
BLABELS = ["Correct", "Wrong (made up)", 'Said "I don\'t know"']
COLORS = ["#D85A30", "#1D9E75"]
SETUP_LABELS = ["Plain setup", "Checked setup"]
INK = "#444441"
OUT = BENCH / "runs" / "charts" / "simpleqa_clean_rerun.png"


def main():
    y = np.arange(len(BUCKETS))
    h = 0.36
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.2), sharey=True)
    for ax, (runs_dir, title) in zip(axes, PANELS):
        card = json.loads((BENCH / runs_dir / "scorecard.json").read_text(encoding="utf-8"))
        for ai, arm in enumerate(card["arms"]):
            counts = [arm["counts"][b] for b in BUCKETS]
            rates = [arm["rate"][b] * 100 for b in BUCKETS]
            lo = [arm["ci95"][b][0] * 100 for b in BUCKETS]
            hi = [arm["ci95"][b][1] * 100 for b in BUCKETS]
            xerr = [[r - l for r, l in zip(rates, lo)], [u - r for r, u in zip(rates, hi)]]
            ypos = y + (h / 2 + 0.02 if ai == 1 else -h / 2 - 0.02)
            ax.barh(ypos, rates, height=h, color=COLORS[ai], zorder=2, label=SETUP_LABELS[ai])
            ax.errorbar(rates, ypos, xerr=xerr, fmt="none", ecolor=INK,
                        elinewidth=1.3, capsize=3.5, zorder=3)
            for yy, cc, uu in zip(ypos, counts, hi):
                ax.text(uu + 2, yy, str(cc), va="center", ha="left", fontsize=11, color=INK)
        ax.set_title(title, fontsize=12.5, weight="bold", color=INK, loc="left", pad=10)
        ax.set_xlim(0, 108)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_xlabel("answers out of 100 questions", fontsize=10.5, color=INK)
        ax.tick_params(colors=INK, length=0)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#B4B2A9")
        ax.grid(axis="x", color="#888780", alpha=0.18, zorder=0)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(BLABELS, fontsize=12, color=INK)
    axes[0].invert_yaxis()
    fig.suptitle("Clean rerun: plain setup against checked setup",
                 fontsize=14.5, weight="bold", color="#2C2C2A", x=0.01, ha="left", y=0.99)
    fig.text(0.01, 0.915, "Same model (Claude Opus 4.8) and same 100 questions in every bar. "
             "Thin lines show the 95% range that luck could cover.",
             fontsize=10, color="#5F5E5A", ha="left")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", bbox_to_anchor=(0.995, 1.0), ncol=2,
               fontsize=11, frameon=False)
    fig.tight_layout(rect=[0, 0, 1, 0.9])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=200, bbox_inches="tight", facecolor="white")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
