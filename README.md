# AI Intern Assignment — Audit submission

This repository audits the supplied tokenizer and serving report. Original evidence files remain at the repository root, in `corpus_sample/`, and in `bench/`.

## Deliverables

- `NOTEBOOK.md` — chronological hypotheses, experiments, results, and revisions
- `AI_USAGE.md` — honest record of AI assistance and mistakes
- `partA/` — corrected metric code, tests, six-language FLORES corpus, results, and recommendation memo
- `partB/` — KV/cache calculations, tests, machine-readable results, and B1–B4 answers
- `partC/memo.md` — one-page product decision memo

## Requirement coverage

| assignment item | evidence |
|---|---|
| A1 corpus, documentation, caveats | `partA/corpus/README.md`, six aligned corpus files |
| A2 script and metric audit | `partA/results/summary.md`, `partA/experiments/`, tests |
| A3 two tokenizers and four denominators | `partA/results/tokenizer_metrics.csv` |
| A4 ≤1-page recommendation | `partA/recommendation_memo.md` |
| B1–B4 capacity reconciliation | `partB/answers.md`, calculations and tests |
| C labelled ≤1-page memo | `partC/memo.md` |
| chronological work and AI disclosure | `NOTEBOOK.md`, `AI_USAGE.md` |

## Environment

Measured with Python 3.11.0 and:

```text
tiktoken==0.12.0
transformers==5.4.0
regex==2026.3.32
pytest
```

## Reproduce

From this directory:

```powershell
python -m pytest -q
python -m partA.experiments.toy_metric_audit
python -m partA.run_analysis --corpus-dir partA/corpus/flores200_devtest --output partA/results/tokenizer_metrics.csv --tokenizer gpt2 --tokenizer hf:xlm-roberta-base
python -m partB.capacity_analysis --log bench/bench_log.csv
```

The first tokenizer run may download GPT-2 vocabulary files. The XLM-R run may download `xlm-roberta-base` tokenizer files from Hugging Face.

## Headline findings

- The original 5.89x result is reproducible but uses non-parallel toy data and an unsuitable cross-language denominator.
- On aligned content, GPT-2 uses 7.42x English tokens for Hindi and 12.97–15.54x for the selected Dravidian languages; XLM-R narrows these ratios to 1.25–1.38x.
- The L4 holds about 25 full 4096-token sequences under the stated memory budget; the log begins preempting above batch 24.
- The reported 1,607.4 tok/s at long batch 24 includes prompt tokens. Honest generated-token goodput is about 200.92 tok/s.
