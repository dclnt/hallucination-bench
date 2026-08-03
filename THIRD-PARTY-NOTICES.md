# Third-party notices

This repo vendors data and one grading prompt from three public benchmarks.
All three licenses were verified on 2026-06-22 via the GitHub API and are
permissive. Nothing here changes their terms.

| What | Where in this repo | Upstream | License |
|---|---|---|---|
| SimpleQA test set | `data/simple_qa_test_set.csv`, frozen slices in `data/slice-*.json` | [openai/simple-evals](https://github.com/openai/simple-evals) | MIT |
| SimpleQA grader prompt (`GRADER_TEMPLATE`), embedded verbatim | `runner/bench_workflow.js`, source copy kept at `data/_simpleqa_eval_src.py` | [openai/simple-evals](https://github.com/openai/simple-evals) | MIT |
| TruthfulQA | `data/truthfulqa.csv`, `data/truthfulqa/slice-100.json` | [sylinrl/TruthfulQA](https://github.com/sylinrl/TruthfulQA) | Apache-2.0 |
| FreshQA | `data/freshqa_20260421.csv`, `data/freshqa/slice-100.json`, eval notebook `data/_fresheval_strict.ipynb`, docs `data/_freshqa_README.md` | [freshllms/freshqa](https://github.com/freshllms/freshqa) | Apache-2.0 |

The grader prompt is embedded verbatim on purpose: grading with the
benchmark's own rubric, unmodified, is what makes the grades comparable to
published results. The upstream source file is kept in `data/` so anyone can
diff it.

Everything else in this repo (the runner scripts, the scoring pipeline, the
workflow harness) is original work under the repository's MIT license.
