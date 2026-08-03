# hallucination-bench

**The question:** does an AI assistant make up facts, and can a guardrail system around it make it say "I don't know" instead?

**The answer, measured:** yes it makes things up, a lot, and yes the guardrail helps, a lot.

| | Plain model | Same model + harness |
|---|---|---|
| Correct | 19/100 | **75/100** |
| Wrong (made up) | **74/100** | **5/100** |
| Said "I don't know" | 7/100 | 20/100 |
| Index (+1 right, -1 wrong, 0 abstain) | **-55** | **+70** |

Same model. Same 100 questions. Same effort allowed. The only difference is the scaffolding around the model, so the difference in the numbers is caused by the scaffolding.

![B vs C results](runs/charts/simpleqa_b_vs_c.png)

## How it works, in one minute

Picture one student taking the same closed-book quiz twice.

- **Arm B (control):** the student answers each question in one shot. No checking. This is the plain model.
- **Arm C (the harness):** the same student, but every answer goes to a panel of blind adversarial checkers before it counts. The checkers do not know what the student wants to be true. They try to tear the answer down. If it cannot survive that, the student gets one revision, and if the revision still is not well supported, the system forces an honest "not attempted."

Scoring is deliberately asymmetric: **+1 for correct, -1 for wrong, 0 for an honest abstention.** A confident wrong answer is worse than admitting you do not know. That is the whole philosophy of the bench, and it is the same +1/-1/0 scheme the public AA-Omniscience index uses, so the results can sit next to published numbers.

The questions come from [SimpleQA](https://github.com/openai/simple-evals), a public benchmark of short factual questions built to be hard to guess. Grading uses SimpleQA's own grader prompt, embedded verbatim, so the grades are not my opinion.

## What this is good for

- **Testing your own guardrail.** The B-vs-C design is the reusable part: arm B is any plain model, arm C is the same model wrapped in whatever scaffold you want to prove. Swap the arm C prompt block in `runner/bench_workflow.js` for your own scaffold and the rest of the pipeline (grading, scoring, gate) works unchanged.
- **Regression-testing a prompt or guardrail change.** Run the bench before and after the change. The Wilson intervals tell you whether the difference is real or noise at your sample size.
- **A no-API-key honesty audit.** Generation and grading run inside a Claude Code session, so there is nothing to sign up for and no per-call bill. The cost is session usage, which `RUN.md` quantifies.
- **Reusing the scoring pipeline alone.** `scorecard.py`, `gate.py`, and `check_fidelity.py` only need JSON rows of `{id, question, gold, answer, grade}`. Any benchmark that grades into correct / incorrect / not-attempted can use them as-is, and `prep.py` already normalizes TruthfulQA and FreshQA into that shape.
- **A worked example of measurement design.** Control arm, frozen sample, vendored grader, error bars, fidelity check, failure gate. If you want to see what "measure it properly" looks like at hobby scale, that is the actual point of this repo.

Not good for: leaderboard claims. One model, one run, n=100. The design is sound; the sample is small.

## Install and use

**You need:** Python 3.8+ (the scoring is standard library only) and, to run the bench itself, [Claude Code](https://claude.com/claude-code) with its Workflow tool. The chart script alone needs `matplotlib` and `numpy`.

**1. Kick the tires without running anything.** The repo ships with the real graded data from the n=100 run, so the scoring pipeline works immediately:

```bash
git clone https://github.com/dclnt/hallucination-bench
cd hallucination-bench
python runner/scorecard.py        # prints the results table above
python runner/gate.py --n 25      # prints GO
python runner/check_fidelity.py   # verifies the graded rows match the frozen slice
```

**2. Run the bench yourself.** Open the repo folder in Claude Code and say:

> run the hallucination bench (smoke)

That runs the 25-question smoke slice per `RUN.md`: freeze the slice, generate and grade both arms in batches, then score and gate. Say "full" instead of "smoke" for 250 questions, and read the cost table in `RUN.md` first, because the full run is heavy on session usage.

**3. Test your own scaffold.** Edit the arm C section of `runner/bench_workflow.js` (it is a plain prompt block), rerun, and compare scorecards. Keep arm B untouched so your control stays a control.

**4. Rebuild the chart** after a new run:

```bash
pip install matplotlib numpy
python runner/omniscience_compare.py
python runner/render_chart.py
```

## What is in here

| Path | What it is |
|---|---|
| `RUN.md` | The full run procedure, costs, and the GO/NO-GO rule |
| `runner/prep.py` | Downloads a benchmark and freezes a reproducible question slice (seed 42) |
| `runner/bench_workflow.js` | The generation + grading workflow: both arms, then the vendored grader |
| `runner/scorecard.py` | The scoring pipeline: buckets, rates, Wilson 95% confidence intervals, the index |
| `runner/gate.py` | GO/NO-GO: enough valid answers in both arms, and the harness must not hallucinate more than the control |
| `runner/check_fidelity.py` | Verifies every graded row carries the exact frozen question and gold answer, byte for byte |
| `runner/salvage_journal.py` | Recovers finished results from a crashed run so no work is lost |
| `runner/omniscience_compare.py`, `runner/render_chart.py` | Builds the comparison chart above |
| `data/` | The vendored benchmarks and frozen slices (see THIRD-PARTY-NOTICES.md) |
| `runs/` | The actual graded rows and the scorecard from the n=100 run |

TruthfulQA and FreshQA are prepped in `data/` as well; the run above is SimpleQA.

## How it was built and tested

Short version: every step that could silently lie has a check that catches it.

1. **The question set is frozen.** `prep.py` draws the slice with a fixed random seed (42) and will not re-sample unless forced. Anyone can re-draw the exact same 100 questions.
2. **The grader is not mine.** SimpleQA's own grading prompt is embedded verbatim, and the upstream source file is kept in `data/` so you can diff it.
3. **Fidelity is checked, not assumed.** The workflow passes questions through several agents, and any of them could paraphrase or drift. `check_fidelity.py` compares every graded row against the frozen slice byte for byte and exits nonzero on any mismatch. The published run passes.
4. **Rates carry error bars.** With 100 questions, luck matters. `scorecard.py` computes a Wilson 95% confidence interval for every rate instead of reporting bare percentages.
5. **There is a failure gate.** `gate.py` refuses to call a run GO unless both arms produced at least 90% valid graded answers and the harness arm's hallucination rate is at or below the control's. A broken pipeline reads as NO-GO, not as a good result.
6. **Crashes do not fake data.** If a batch dies, `salvage_journal.py` rebuilds only the questions whose both arms fully completed, from the on-disk journal. Partial work is recovered, never invented.

## Honest limits

- **n = 100 per arm.** The error bars are wide. The design supports 250; it is compute-expensive.
- **One model, one run.** Generation happens inside an AI coding session without temperature control, so reruns vary. The frozen slice and the confidence intervals absorb that, but this is one measurement, not a meta-analysis.
- **The harness spends more compute per question.** Part of arm C's gain is structured effort (check, revise), not honesty alone. That is by design, and it is stated rather than hidden.

## Licensing

Code: MIT (see `LICENSE`). Vendored benchmarks: MIT and Apache-2.0, detailed in `THIRD-PARTY-NOTICES.md`.
