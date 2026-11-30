# hallucination-bench

**The question:** does an AI model make up facts, and can a checking system make the model say "I don't know" instead?

**What I did:** I ran the same 100 fact questions through one AI model twice. The first pass was the plain model. The second pass was the same model with a checking system around it.

**What I found:** in the cleanest run, with web search and other tools turned off for both setups, the checked setup gave 5 wrong answers against the plain setup's 34, a gap that luck is unlikely to explain. The checked setup also gave fewer correct answers, 29 against 47, and said "I don't know" 66 times against 19. With web search allowed, the checked setup did better on both counts: 91 correct against 67, and 1 wrong against 30. Two of the checked setup's no-tools answers still drew on outside help, and the section "Clean rerun: only the lookups change" gives the counts without them.

**How I got there:** in the first run, wrong answers fell from 74 to 5, and correct answers rose from 19 to 75. That run did not block either setup from looking facts up, so the first run cannot separate checking from looking up. A second run blocked lookups but changed two other things at the same time. The third run, the clean rerun, ran both setups with and without web search and kept everything else the same. The runs did not all use the same amount of background text, so compare the two setups inside one run, not across runs.

I designed the test, and the section "How it was built" says who did what.

![Clean rerun: plain setup against checked setup, with no tools and with web search](runs/charts/simpleqa_clean_rerun.png)

The chart shows the clean rerun. Each bar counts answers out of 100 questions, and each thin line shows the range that luck could cover.

The table below shows the first run.

| Out of 100 questions | Plain setup | Checked setup |
|---|---:|---:|
| Correct | 19 | **75** |
| Wrong (made up) | **74** | **5** |
| Said "I don't know" | 7 | 20 |
| Score (+1 correct, -1 wrong, 0 for "I don't know") | **-55** | **+70** |

## How the test works

Picture one student taking the same quiz twice.

- **Plain setup:** the student answers each question in one shot, with no checking.
- **Checked setup:** the same student answers, names the fact behind the answer, and says whether the answer is a guess. Two checkers then see only the question and the answer, not how the student got there. One checker confirms the answer only when sure. The other checker tries to prove the answer wrong. If both checkers confirm and the student was confident, the answer counts. If not, the student gets one more try and must say "not attempted" unless the student is truly confident.

The student is Claude Opus 4.8, the same AI model in both setups. The checking system is the AI Guardrail Harness, a separate project of mine.

**One limit to know up front:** the first run did not block either setup from looking facts up. The plain setup's instructions ask for a short answer in one shot. The checked setup's instructions ask for the fact behind each answer and for two rounds of checking, so the checked setup had more room to look facts up. The first run does not separate "checking" from "looking up". The section "Rerun with lookups blocked" shows what happened with lookups removed.

**Scoring:** +1 for a correct answer, -1 for a wrong answer, 0 for an honest "I don't know". A confident wrong answer is worse than admitting a gap, so a wrong answer costs a point. The AA-Omniscience index, a public score for AI models, uses the same rule.

**Questions and grading:** the questions come from [SimpleQA](https://github.com/openai/simple-evals), a public set of short fact questions built to be hard to guess. An AI grader marks each answer by following SimpleQA's own grading instructions, and the grader does not know which setup wrote the answer. The grading rules are SimpleQA's, not my opinion.

## Why the result can be trusted

Every step that could quietly go wrong has a check that catches it.

1. **The questions are frozen.** `prep.py` picks the 100 questions with a fixed random seed (a number that makes the same draw repeatable). Anyone can redraw the same 100 questions.
2. **The grading rules are not mine.** SimpleQA's grading instructions are copied word for word, and the original source file sits in `data/` for comparison.
3. **Nothing gets reworded along the way.** `check_fidelity.py` compares every graded question and reference answer with the frozen set, character for character. The published run passes.
4. **Every rate carries error bars.** With 100 questions, luck matters. `scorecard.py` reports a Wilson 95% confidence interval (a range showing how much luck could move a score) for every rate.
5. **A broken run cannot pass.** `gate.py` says GO only when both setups produced valid graded answers for at least 90% of the questions and the checked setup has no more wrong answers than the plain setup.
6. **A crash cannot invent data.** `salvage_journal.py` recovers only the questions that both setups fully finished, using the saved work log.

## Rerun with lookups blocked

The first run let the checked setup look facts up. I reran the same 100 questions with the lookup tools removed from both setups, so every answer came from the model's memory alone.

| Out of 100 questions | Plain setup | Checked setup |
|---|---:|---:|
| Correct | 33 | 23 |
| Wrong (made up) | 11 | 6 |
| Said "I don't know" | 56 | 71 |
| Score (+1 correct, -1 wrong, 0 for "I don't know") | +22 | +17 |

- **The first run's big lead did not hold.** With lookups blocked, the checked setup got fewer correct answers than the plain setup, 23 against 33.
- **The checked setup still gave fewer wrong answers, 6 against 11.** The error bars overlap (3 to 12 against 6 to 19), so luck could explain that gap.
- **The checked setup said "I don't know" more often,** 71 times against 56.
- **The two runs are not a clean pair.** The rerun also gave both setups less background text before each question and an added instruction to answer from memory. The plain setup's wrong answers fell from 74 to 11 between the runs, and the rerun cannot say which of the three changes caused that fall. The clean rerun below tests that.

The rerun's graded answers and scorecard are in `runs/no-lookup/`, and `python runner/scorecard.py --runs-dir runs/no-lookup --label simpleqa-no-lookup` reproduces the table.

## Clean rerun: only the lookups change

The rerun above changed three things at once, so I ran a cleaner one. Both setups answered the same 100 questions twice: once with web search allowed and once with no tools at all. Nothing else differed between the two runs: the same short background text, the same question wording, no "answer from memory" instruction, the same model (Claude Opus 4.8) and the same grader. A check of every answer's work log found no tool use beyond what each run allowed, apart from the reviewer calls described under the limits below.

| Out of 100 questions | Plain, no tools | Checked, no tools | Plain, web search | Checked, web search |
|---|---:|---:|---:|---:|
| Correct | 47 | 29 | 67 | 91 |
| Wrong (made up) | 34 | 5 | 30 | 1 |
| Said "I don't know" | 19 | 66 | 3 | 8 |
| Score (+1 correct, -1 wrong, 0 for "I don't know") | +13 | +24 | +37 | +90 |

- **Checking alone cut wrong answers.** With no tools, wrong answers fell from 34 to 5. The error bars do not overlap (25 to 44 against 2 to 11), so luck is an unlikely explanation.
- **With no tools, checking also cost right answers.** Correct answers fell from 47 to 29, because the checked setup said "I don't know" 66 times.
- **With web search, checking helped on both counts.** Wrong answers fell from 30 to 1 (error bars 22 to 40 against 0 to 5), and correct answers rose from 67 to 91 (57 to 75 against 84 to 95).
- **The added instruction may explain the rerun above.** With no tools and no "answer from memory" instruction, the plain setup gave 34 wrong answers, not 11. That suggests the instruction, rather than the missing lookups, drove the fall in the rerun above. The two counts come from separate runs, and the grader's setup also differed between them, so this is not proven.

Limits of the clean rerun:

- **Less background text than the first run.** Both clean runs, grader included, used much less background text than the first run, so compare them with each other, not with the first run's numbers.
- **Web search only.** The web search runs could search and nothing else. The first run's setups also had page fetching, file reading and a shell. I could not find the first run's work logs, so whether it used them is unknown.
- **Two answers with outside help.** The model can consult a stronger reviewer model (an "advisor"), and no tool setting blocks that. I reran every answer where that happened. After three reruns, 2 checked answers with no tools still had such a call (one graded wrong, one correct). Without them, the checked no-tools result is 28 correct, 4 wrong and 66 "I don't know" out of 98.

The graded answers are in `runs/clean-blocked/` (no tools) and `runs/clean-search/` (web search). These two commands reproduce the table:

```bash
python runner/scorecard.py --runs-dir runs/clean-blocked --label simpleqa-clean-blocked
python runner/scorecard.py --runs-dir runs/clean-search --label simpleqa-clean-search
```

## Honest limits

- **100 questions per setup.** The error bars are wide. The design supports 250 questions, and that larger run costs much more computing time.
- **One model, one run.** A second run can give different numbers.
- **The checked setup works harder.** The checked setup spends more effort on each question than the plain setup does.
- **Lookups were not blocked in the first run.** Either setup could look facts up, so the first run does not show what checking alone would do. The rerun blocks lookups, but the rerun changed two other things at the same time. The clean rerun changes only the lookups, with less background text than the first run.
- **Checking alone cut wrong answers in one clean run.** In the clean rerun with no tools, the checked setup gave 5 wrong answers against 34, outside the error bars. That is one run of 100 questions, so a larger run is the next step.

## How it was built

I designed the test; AI tools wrote the code under my direction.

- **My decisions:** the question to test, the two-setup comparison, the +1/-1/0 scoring rule, the use of a public question set with its own grader, and the six checks above.
- **What AI tools did:** wrote the Python and JavaScript, and ran the questions.
- **My review:** I reviewed the results and the checks before publishing.

## Run it yourself

The repo includes the graded answers from the first 100-question run, so three commands reproduce the first run's numbers with nothing to install beyond Python:

```bash
python runner/scorecard.py        # prints the results table
python runner/gate.py --n 25      # prints GO
python runner/check_fidelity.py   # confirms no question or answer was altered
```

[RUN.md](RUN.md) covers installing, running the full test, the cost, and reusing the tools on another checking system.

## What is in here

| Path | What it is |
|---|---|
| `RUN.md` | Install steps, the full run procedure, costs, and the GO rule |
| `runner/prep.py` | Downloads a question set and freezes a repeatable sample |
| `runner/bench_workflow.js` | Runs both setups on each question, then grades the answers |
| `runner/scorecard.py` | Counts results and computes the error bars and the score |
| `runner/gate.py` | Decides GO or NO-GO for a run |
| `runner/check_fidelity.py` | Confirms each graded row matches the frozen question and answer |
| `runner/salvage_journal.py` | Recovers finished work after a crash |
| `runner/render_clean_chart.py` | Draws the clean rerun chart above |
| `runner/omniscience_compare.py`, `runner/render_chart.py` | Build the first run's chart, `runs/charts/simpleqa_b_vs_c.png` |
| `data/` | The public question sets and the frozen samples (see `THIRD-PARTY-NOTICES.md`) |
| `runner/agents/bench-closed-book.md` | The no-tools setup used for the rerun with lookups blocked |
| `runs/` | The graded answers and the scorecard from the first 100-question run |
| `runs/no-lookup/` | The graded answers and the scorecard from the rerun with lookups blocked |
| `runner/agents/bench-lean.md`, `runner/agents/bench-lean-search.md` | The two setups for the clean rerun, identical except that one has web search |
| `runs/clean-blocked/`, `runs/clean-search/` | The graded answers and the scorecards from the clean rerun |

Two more public question sets, TruthfulQA and FreshQA, are prepared in `data/`. The published run uses SimpleQA.

## Licensing

The code uses the MIT license, a standard free-to-reuse license (see `LICENSE`). The included question sets use the MIT and Apache-2.0 licenses, both free to reuse, detailed in `THIRD-PARTY-NOTICES.md`.
