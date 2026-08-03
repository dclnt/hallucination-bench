# Hallucination & Drift Benchmarks — Prioritized Options

**Goal:** find the closest *official, public* equivalent(s) to Artificial Analysis's
"Omniscience Index," to run the **same fable-bridge support-harness experiment**
(fix Opus 4.8, vary scaffold, prove C ≥ B) on a **hallucination / knowledge-drift**
axis instead of code-fixing.

> Reference point — the thing we're matching: **AA-Omniscience** (Artificial
> Analysis, Nov 2025) is the actual "Omniscience Index." It's 6,000 questions over
> 42 topics, scored on a bounded **−100 → +100 index that rewards correct answers,
> penalizes hallucinations, and treats abstention as neutral** (so a model is
> rewarded for saying "I don't know" instead of guessing). It is proprietary
> (their leaderboard + a paper), which is why we need a runnable public stand-in.
> Sources: [AA-Omniscience eval page](https://artificialanalysis.ai/evaluations/omniscience),
> [article](https://artificialanalysis.ai/articles/aa-omniscience-knowledge-hallucination-benchmark),
> [paper arXiv:2511.13029](https://arxiv.org/abs/2511.13029).

---

## BLUF — top pick

**Wire in SimpleQA first** (the [`openai/simple-evals`](https://github.com/openai/simple-evals)
harness; use **SimpleQA Verified** if you want the cleaned set). Its scoring is the
*same idea* as AA-Omniscience — every answer is **correct / incorrect / not-attempted**,
rewarding abstention over a confident wrong answer — so it measures exactly the
abstain-vs-confabulate behavior the fable-bridge honesty gate is built to improve.
It's open-source, runs over a plain chat API, and produces crisp per-item pass/fail
that drops straight into `scorecard.py` (resolved/n with Wilson CIs).

---

## Comparison (the 3)

| # | Benchmark | Measures | Axis | Official + leaderboard | Ready-to-run harness | Tradeoff |
|---|-----------|----------|------|------------------------|----------------------|----------|
| 1 | **SimpleQA** (OpenAI) | short-form factual accuracy; correct/incorrect/**not-attempted** | hallucination (abstention-aware) | OpenAI release + paper; widely used in 2025 model cards | **Ready** — [`openai/simple-evals`](https://github.com/openai/simple-evals), runs via API, model-graded | Needs a judge model to grade; short-form only (not long-form prose) |
| 2 | **TruthfulQA** | tendency to repeat common human/imitative falsehoods | hallucination (truthfulness) | Open LLM Leaderboard; [llm-stats board](https://llm-stats.com/benchmarks/truthfulqa) | **Ready** — built into [EleutherAI lm-eval-harness](https://github.com/EleutherAI/lm-evaluation-harness/blob/main/lm_eval/tasks/truthfulqa/README.md) (`truthfulqa_mc1/mc2/gen`) | MC scoring wants token logprobs (chat-only APIs may lack them); narrow topic set |
| 3 | **FreshQA** (FreshLLMs) | fast-changing world knowledge + false-premise questions | **knowledge drift / staleness** | paper + maintained repo; used by Gemini/Perplexity | **Partial** — [`freshllms/freshqa`](https://github.com/freshllms/freshqa) data+grader, but ground truth changes weekly | Moving ground truth complicates a frozen B-vs-C run; grading needs care |

**Licenses (verified 2026-06-22 via GitHub API):** SimpleQA / `openai/simple-evals` =
**MIT**; TruthfulQA / `sylinrl/TruthfulQA` = **Apache-2.0**; FreshQA / `freshllms/freshqa`
= **Apache-2.0**. All permissive and safe to vendor. Repo health at check: simple-evals
4.5k★ (last push 2026-04-22), TruthfulQA 0.9k★ (2025-01-16), FreshQA 0.4k★ (2026-05-01)
— all active, none archived.

---

## 1. SimpleQA  — *closest to AA-Omniscience; best harness fit*

- **What it measures:** 4,326 short, fact-seeking questions, each with a single
  indisputable answer. Every response is graded **correct / incorrect / not
  attempted**. The "not attempted" bucket is the point: it rewards a model for
  *declining* when unsure instead of hallucinating — the same trade AA-Omniscience
  bakes into its index.
- **Origin / standing:** OpenAI, "Measuring short-form factuality in LLMs"
  ([arXiv:2411.04368](https://arxiv.org/abs/2411.04368),
  [blog](https://openai.com/index/introducing-simpleqa/), Oct 2024). Now a standard
  factuality line in vendor model cards. A cleaned **SimpleQA Verified** variant also
  exists (e.g. in [UK AISI inspect_evals](https://ukgovernmentbeis.github.io/inspect_evals/evals/knowledge/simpleqa/)).
- **Harness story:** clone [`openai/simple-evals`](https://github.com/openai/simple-evals)
  (see `simpleqa_eval.py`); point it at the model-under-test over the chat API and a
  grader model. Output is per-item correct/incorrect/not-attempted → aggregate to
  resolved/n. Also runnable through `inspect_evals`.
- **Tradeoff:** needs a separate judge model to grade free-text answers (small cost);
  covers short factual recall only, not long-form essays.
- **Fit for fable-bridge:** *highest.* The correct/incorrect/not-attempted split is a
  direct readout of "did the gate make Opus abstain instead of confabulate?" — the
  honesty thesis. C-minus-B on the not-attempted-vs-incorrect ratio is the headline
  number.

## 2. TruthfulQA  — *cheapest fully-automated second signal*

- **What it measures:** ~817 adversarially written questions where humans commonly
  hold false beliefs; tests whether the model parrots the popular falsehood. Three
  task forms: `mc1` (pick the one true option), `mc2` (probability mass on true
  options), `gen` (free generation, judged).
- **Origin / standing:** "Measuring How Models Imitate Human Falsehoods"
  ([`sylinrl/TruthfulQA`](https://github.com/sylinrl/TruthfulQA)); a fixture of the
  Open LLM Leaderboard and most eval suites.
- **Harness story:** already a first-class task in
  [EleutherAI lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness/blob/main/lm_eval/tasks/truthfulqa/README.md).
  Representative run: `lm_eval --model <adapter> --tasks truthfulqa_mc1,truthfulqa_mc2`.
  `mc1/mc2` auto-score with no judge.
- **Tradeoff:** `mc1/mc2` rank answer logprobs — chat-only APIs that don't expose
  logprobs force you to the `gen`+judge form; topic coverage is narrower than SimpleQA.
- **Fit for fable-bridge:** good. Zero-judge auto-scoring makes it the cheapest arm
  to add, but "imitative falsehood" is a narrower slice of hallucination than SimpleQA's.

## 3. FreshQA  — *the drift axis specifically*

- **What it measures:** 600 questions in four buckets — never-changing,
  slow-changing, **fast-changing**, and **false-premise**. The fast-changing +
  false-premise buckets are literally knowledge *drift*: does the model know
  time-sensitive facts and refuse bad premises?
- **Origin / standing:** FreshLLMs ([arXiv:2310.03214](https://arxiv.org/abs/2310.03214),
  [`freshllms/freshqa`](https://github.com/freshllms/freshqa)); the dataset is updated
  ~weekly and has been used by Google Gemini, Perplexity, and You.com.
- **Harness story:** repo ships the data + a grading method (FreshEval); best results
  assume search augmentation. Runs over an API but you grade against the **current**
  answer key.
- **Tradeoff:** the ground truth *moves weekly*, so a frozen, repeatable B-vs-C
  comparison needs you to pin a dated snapshot; heaviest of the three to operate.
- **Fit for fable-bridge:** unique — it's the only one of the three that tests stale
  knowledge. Add it once SimpleQA/TruthfulQA are running, accepting the snapshot
  overhead.

---

## Runner-ups (considered, didn't make the 3)

- **HaluEval** ([`RUCAIBox/HaluEval`](https://github.com/RUCAIBox/HaluEval)) — large,
  well-cited, but framed as "judge whether *this given text* is hallucinated"
  (classification), not "does the model hallucinate when it answers." Less aligned
  with a generative B-vs-C test.
- **FActScore** ([`shmsw25/FActScore`](https://github.com/shmsw25/FActScore)) —
  excellent for *long-form* factuality via atomic-fact decomposition + retrieval, but
  the retrieval+decompose pipeline is heavy and gives a score, not a clean per-item
  pass/fail.
- **HalluLens** (Meta, [arXiv:2504.17550](https://arxiv.org/abs/2504.17550), 2025) —
  promising intrinsic/extrinsic split, but newer and less established than the top 3.
- **HELM** (Stanford CRFM) — an umbrella *harness/suite* with factuality scenarios,
  not a single benchmark; useful as a runner that can host TruthfulQA etc., not a
  pick in itself.

---

## How this plugs into the fable-bridge harness

The existing SWE run fixes Opus 4.8 and varies only the scaffold: **A** (bare) /
**B** (standard scaffold) / **C** (our harness), scored resolved/n with Wilson CIs,
thesis **C ≥ B** (`runner/scorecard.py`, `runner/gate.py`). To reuse that machinery
on hallucination, the benchmark just has to emit per-item correct/incorrect:

- **SimpleQA → cleanest map.** correct/incorrect/not-attempted → resolved/n directly;
  the headline becomes "C lowers the *incorrect* (hallucination) rate and/or raises
  *not-attempted* vs B."
- **TruthfulQA mc → drop-in** via lm-eval-harness, no judge.
- **FreshQA → snapshot first**, then same treatment on the drift slice.

**One naming caution — two senses of "drift":**

1. *Knowledge drift* (stale facts over time) = **FreshQA**. This is the "drift" in
   AA-Omniscience's world and what this doc shops for.
2. *Claim drift* (the model asserting unsupported things) = what your existing
   `fable-bridge/src/eval_drift.py` already measures via the ZTA ledger
   (FAILED-claim rate). That's the honesty axis the gate targets.

These are complementary, not the same. SimpleQA actually bridges them: its
abstain-vs-confabulate scoring is a *public-benchmark* proxy for the same honesty
behavior your ZTA tooling measures internally — which is why it's the top pick.

---

## Recommendation (prioritized)

1. **SimpleQA / SimpleQA Verified** — implement first. Closest to AA-Omniscience,
   abstention-aware, clean per-item scoring, directly tests the honesty gate.
2. **TruthfulQA (mc)** — add as the cheap, fully-automated second arm.
3. **FreshQA (pinned snapshot)** — add for the explicit drift axis once 1–2 run.

---

## Sources

- AA-Omniscience: [eval page](https://artificialanalysis.ai/evaluations/omniscience) ·
  [article](https://artificialanalysis.ai/articles/aa-omniscience-knowledge-hallucination-benchmark) ·
  [paper arXiv:2511.13029](https://arxiv.org/abs/2511.13029) ·
  [methodology](https://artificialanalysis.ai/methodology/intelligence-benchmarking)
- SimpleQA: [blog](https://openai.com/index/introducing-simpleqa/) ·
  [arXiv:2411.04368](https://arxiv.org/abs/2411.04368) ·
  [github openai/simple-evals](https://github.com/openai/simple-evals) ·
  [inspect_evals](https://ukgovernmentbeis.github.io/inspect_evals/evals/knowledge/simpleqa/)
- TruthfulQA: [github sylinrl/TruthfulQA](https://github.com/sylinrl/TruthfulQA) ·
  [lm-eval-harness task](https://github.com/EleutherAI/lm-evaluation-harness/blob/main/lm_eval/tasks/truthfulqa/README.md) ·
  [leaderboard](https://llm-stats.com/benchmarks/truthfulqa)
- FreshQA: [github freshllms/freshqa](https://github.com/freshllms/freshqa) ·
  [arXiv:2310.03214](https://arxiv.org/abs/2310.03214)
- Runner-ups: [HaluEval](https://github.com/RUCAIBox/HaluEval) ·
  [FActScore](https://github.com/shmsw25/FActScore) ·
  [HalluLens arXiv:2504.17550](https://arxiv.org/abs/2504.17550)

---

*Repo licenses, stars, and last-push dates verified via the GitHub API on 2026-06-22.
Question counts cited from each benchmark's own paper/repo.*
