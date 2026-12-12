# Assignment Lab Notebook

This notebook records the work chronologically. Each claim will include a hypothesis, an exact experiment, its measured result, and the resulting conclusion or revision.

## 2026-12-11 — Initial setup

### Observation

The starter kit contains the previous intern's tokenizer script, report, English and Hindi sample corpora, model specification, and serving benchmark log.

### Hypothesis

Before changing any code, running `fertility.py` unchanged should reproduce the tokenizer values reported in `REPORT_v0.md`.

### Planned experiment

1. Check the Python environment and required dependencies.
2. Run the original script unchanged on both supplied sample corpora.
3. Save the exact command and output.
4. Compare the output against `REPORT_v0.md`.

### Result

Environment:

```text
Python 3.11.0
tiktoken 0.12.0
```

Exact command:

```powershell
python fertility.py --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt --tokenizer gpt2
```

The first attempt could not download the GPT-2 vocabulary because network access was blocked. After network access was allowed, the unchanged script produced:

```text
tokenizer: gpt2
lang      fertility (tok/word)    tok/char
------------------------------------------
eng                       1.27       0.226
hin                       7.45       1.579

hin is 5.89x the fertility of eng (worse tokenization)
```

These values exactly match `REPORT_v0.md`: English fertility 1.27, Hindi fertility 7.45, and a Hindi-to-English ratio of 5.89x.

### Revision

The original report is reproducible on the supplied toy corpora. Reproduction does not establish that the script, metric, corpora, or conclusions are valid. The next step is to audit one suspected issue at a time using measured before/after experiments.

## 2026-12-11 — Metric audit with isolated variants

### Hypothesis

The legacy result mixes several choices: literal-space word splitting, macro averaging across lines, and lowercasing. Changing one choice at a time will show the direction and magnitude of each distortion.

### Experiment

I wrote tests first for repeated whitespace, corpus weighting, NFC normalization, empty input, and parallel line counts. The first run failed during collection because `partA.analysis` did not exist:

```powershell
python -m pytest partA/tests/test_analysis.py -q
```

After implementing the tested functions, 7 tests passed. I then ran:

```powershell
python -m partA.experiments.toy_metric_audit
```

### Result

| variant | English | Hindi | Hindi/English |
|---|---:|---:|---:|
| legacy: macro, literal space, lowercase | 1.2652 | 7.4485 | 5.8871x |
| fix whitespace only | 1.2831 | 7.5985 | 5.9221x |
| corpus-weighted totals | 1.2692 | 7.5246 | 5.9285x |
| preserve case | 1.2308 | 7.5246 | 6.1137x |

NFC changed zero toy lines. Reseeding Python's RNG produced identical token IDs.

### Surprise and revision

I initially expected lowercasing to reduce English token count. It increased it on this sample, so I discarded that intuition and retained the measured direction. The repeated-space bug is real but explains less than 1% of the cross-language ratio; it cannot explain the headline gap. The larger conceptual defect is comparing non-parallel content per whitespace word.

## 2026-12-11 — Corpus construction

### Hypothesis

A many-way parallel corpus will let the denominator hold sentence meaning approximately constant and will expose whether the toy Hindi finding generalizes to Dravidian scripts.

### Experiment

Downloaded the official FLORES-200 archive and extracted devtest English, Hindi, Kannada, Tamil, Telugu, and Malayalam with:

```powershell
python -m partA.prepare_corpus --archive partA/corpus/flores200_dataset.tar.gz --output partA/corpus/flores200_devtest
```

The extractor applies NFC, rejects blank lines, and verifies equal line counts. Archive SHA-256: `B8B0B76783024B85797E5CC75064EB83FC5288B41E9654DABC7BE6AE944011F6`.

### Result

Six languages × 1,012 aligned sentences = 6,072 records. All files passed alignment and non-empty checks.

### Revision

FLORES is suitable for content-matched tokenizer comparison but not for casual assistant traffic. The final memo must treat it as directional and request production shadow measurement.

## 2026-12-11 — Corrected multilingual analysis

### Hypothesis

The old “Indic scripts inherently cost roughly 6x” conclusion will not hold across languages or a multilingual tokenizer.

### Experiment

After a failing import test and a passing implementation test, I ran:

```powershell
python -m partA.run_analysis --corpus-dir partA/corpus/flores200_devtest --output partA/results/tokenizer_metrics.csv --tokenizer gpt2 --tokenizer hf:xlm-roberta-base
```

The first XLM-R run downloaded files but ended before writing the CSV; rerunning after the cache was populated wrote all 12 rows. Special tokens were excluded.

### Result

GPT-2 tokens per aligned sentence relative to English: Hindi 7.421x, Kannada 13.584x, Tamil 15.537x, Telugu 12.970x, Malayalam 15.160x. XLM-R ratios: 1.247x, 1.352x, 1.349x, 1.317x, and 1.376x respectively.

Per-word and per-sentence ratios disagree substantially. For XLM-R Malayalam, per-word is 2.018x English while per-sentence is 1.376x.

### Revision

The decision number is tokens per aligned sentence relative to English because it approximately holds content constant. Tokens per word, grapheme, and byte remain diagnostics. A tokenizer is tied to its model, so the recommendation is a compatible model route—not swapping tokenizers under an unchanged model.

## 2026-12-11 — Capacity reconciliation

### Hypothesis

The model specification predicts a KV ceiling near batch 24, and `reported_tok_s` counts prompt plus output tokens.

### Experiment

Tests were written before `capacity_analysis.py`; the first run failed because the module did not exist. The implementation then passed four tests:

```powershell
python -m pytest partB/test_capacity_analysis.py -q
python -m partB.capacity_analysis --log bench/bench_log.csv
```

### Result

- KV bytes/token: 114,688 bytes exactly.
- KV bytes/full sequence: 469,762,048.
- Decimal-memory estimate: 25.715 sequences, so 25 complete sequences.
- Long batch 24: 0.93 KV utilization, zero preemptions.
- Long batch 32/48: 7/23 preempted sequences at 0.97 utilization.
- Batch-24 generated goodput: 200.916 tok/s directly and 200.991 tok/s by subtracting prompt throughput from the rounded reported counter.
- Batch-48 generated goodput: 162.314 tok/s.

### Revision

The log matches the KV-capacity prediction. Queueing 48 requests as two waves of 24 predicts 122.32 seconds and 200.916 generated tok/s, a 23.8% goodput improvement over the overloaded row. This is a prediction, not a measured configuration; the answer labels the assumption and proposes a confirming run.

## 2026-12-11 — Decision memo

### Hypothesis

Under a three-week deadline, one bilingual reviewer is a tighter constraint than the A100.

### Result

A 10,000-pair SFT set would require 333 reviewer-hours at two minutes per pair. The available 30 hours can instead screen 300 prompt outputs and confirm 400 blinded baseline/winner outputs in Hindi and Kannada. An 80-token instruction adds an estimated 11.4% processed-token overhead, while a serial 200-token rewriter adds at least 57% under the stated traffic assumption.

### Revision

Recommend prompt engineering for the launch, with a day-3 kill gate. Do not extrapolate Hindi/Kannada human judgments to Tamil, Telugu, Bengali, or Marathi; hold or label those routes experimental unless native review is added.

## 2026-12-11 — Final requirement and reproducibility review

### Findings

1. The first corpus extractor normalized with a helper that drops blank lines. Although the released files have no blanks, a future blank source row could be silently removed before alignment validation.
2. The second B3 goodput calculation rescaled the reported total by the known output fraction. It agreed numerically but was less independent than subtracting prompt throughput from the reported counter.
3. The Part C memo showed reviewer and serving arithmetic but did not explicitly consume the stated two-week A100 budget.

### Experiments and revisions

Added a failing regression test requiring a blank at row 2 to raise an error, then implemented strict row-preserving normalization in both extraction and analysis loading. Added a failing test for the counter-minus-prompt goodput derivation, then obtained 200.991 tok/s versus 200.916 directly; the 0.075 difference is explained by the logged total being rounded to one decimal. Added an explicit conservative 20 tok/s assumption: 140,000 evaluation output tokens require 1.94 of the available 336 A100-hours.

### Result

The focused suite increased from 14 to 15 passing tests. I reran the complete six-language analysis offline using the pinned XLM-R snapshot; all 12 rows matched the committed CSV with zero language or numeric-field differences. The regenerated Part B JSON matched six checked headline fields exactly. Both one-page memos remain below 500 whitespace-delimited words (363 and 478).

Two attempted all-in-one artifact checks failed because of shell-expression quoting/array behavior. I did not accept either as evidence. Printing the parsed actual and expected values showed they were identical, and a simpler field-by-field comparison then passed `6/6`.
