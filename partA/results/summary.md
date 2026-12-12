# Parts A1–A3: tokenizer audit and corrected analysis

## Reproduction

Environment: Python 3.11.0, `tiktoken==0.12.0`, `transformers==5.4.0`, and `regex==2026.3.32`.

```powershell
python fertility.py --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt --tokenizer gpt2
```

The unchanged script reproduced the report: English 1.27 token/word, Hindi 7.45, ratio 5.89x. Reproduction confirms provenance, not validity.

## A2 — isolated audit findings

Exact evidence command:

```powershell
python -m partA.experiments.toy_metric_audit
```

Full output is in `toy_metric_audit.json`.

### 1. Literal-space splitting is a code bug

`line.split(" ")` creates empty pseudo-words for repeated spaces; both supplied corpora contain one such line. Replacing only that operation with `split()` changes English macro fertility from 1.2652 to 1.2831 (+1.41%) and Hindi from 7.4485 to 7.5985 (+2.01%). The Hindi/English ratio moves from 5.8871 to 5.9221 (+0.59%). The direction proves that the legacy denominator was inflated and fertility understated.

### 2. Mean-of-line-ratios is the wrong aggregation

The script gives a short line and a long line equal weight. After fixing whitespace while holding lowercasing constant, changing from the macro mean to `total tokens / total words` changes English 1.2831→1.2692 (-1.08%) and Hindi 7.5985→7.5246 (-0.97%); the ratio changes 5.9221→5.9285 (+0.11%). The small net ratio does not make the estimator correct: its value depends on arbitrary sentence boundaries.

### 3. Lowercasing is unrepresentative preprocessing

Production requests are not automatically lowercased. Holding whitespace and aggregation fixed, preserving case changes English 1.2692→1.2308 (-3.03%), Hindi remains 7.5246 (the script has no case), and the ratio changes 5.9285→6.1137 (+3.13%). This shows a one-sided distortion rather than reduced noise.

### 4. Tokens per whitespace word is conceptually unsuitable for cross-language cost

Whitespace words do not hold meaning constant across languages. On aligned FLORES sentences with XLM-R, Hindi is only 1.065x English per word but 1.247x per equivalent sentence; Malayalam is 2.018x per word but 1.376x per sentence. A routing-cost metric must compare equivalent content, so tokens per aligned sentence is the decision metric. Per-word, per-grapheme, and per-byte remain diagnostics.

### 5. Suspicious but harmless here

- `random.seed(1337)` is unused by the analysis. Reseeding to 999,999 produced the identical seven token IDs in the probe.
- NFC normalization changed 0/10 English and 0/10 Hindi toy lines. It has zero measured effect here but is a reasonable safeguard for future decomposed Unicode input.

### Corpus defect

Evidence command:

```powershell
Get-Content corpus_sample/eng_sample.txt -TotalCount 1
Get-Content corpus_sample/hin_sample.txt -TotalCount 1
```

Output:

```text
Bengaluru International Airport handled record traffic in March.
मुझे सुबह की चाय बहुत पसंद है।
```

The supplied files are therefore not parallel line-by-line: English line 1 concerns airport traffic while Hindi line 1 says the speaker likes morning tea. The toy ratio does not control for meaning or domain.

## A3 — corrected results

Command:

```powershell
python -m partA.run_analysis --corpus-dir partA/corpus/flores200_devtest --output partA/results/tokenizer_metrics.csv --tokenizer gpt2 --tokenizer hf:xlm-roberta-base
```

XLM-R is a 100-language multilingual model whose tokenizer is based on SentencePiece: https://huggingface.co/docs/transformers/model_doc/xlm-roberta. Special tokens were excluded for both tokenizers. The cached XLM-R snapshot used was `e73636d4f797dec63c3081bb6ed5c7b0bb3f2089`.

Denominators are defined as: whitespace-delimited non-empty words; Unicode extended grapheme clusters (`\X`) excluding whitespace clusters; UTF-8 bytes including spaces; and aligned sentences. These definitions are fixed in `analysis.py` and tested.

| tokenizer | language | tokens/sentence | vs English | tokens/word | tokens/grapheme | tokens/UTF-8 byte |
|---|---|---:|---:|---:|---:|---:|
| GPT-2 | English | 26.72 | 1.000x | 1.235 | 0.243 | 0.205 |
| GPT-2 | Hindi | 198.31 | 7.421x | 7.826 | 3.273 | 0.595 |
| GPT-2 | Kannada | 363.01 | 13.584x | 22.818 | 4.904 | 0.979 |
| GPT-2 | Tamil | 415.19 | 15.537x | 25.047 | 5.010 | 0.997 |
| GPT-2 | Telugu | 346.59 | 12.970x | 20.708 | 5.806 | 0.992 |
| GPT-2 | Malayalam | 405.12 | 15.160x | 27.460 | 6.265 | 0.996 |
| XLM-R | English | 30.30 | 1.000x | 1.400 | 0.276 | 0.232 |
| XLM-R | Hindi | 37.77 | 1.247x | 1.491 | 0.623 | 0.113 |
| XLM-R | Kannada | 40.97 | 1.352x | 2.575 | 0.553 | 0.110 |
| XLM-R | Tamil | 40.86 | 1.349x | 2.465 | 0.493 | 0.098 |
| XLM-R | Telugu | 39.89 | 1.317x | 2.384 | 0.668 | 0.114 |
| XLM-R | Malayalam | 41.69 | 1.376x | 2.826 | 0.645 | 0.102 |

Raw aggregate counts and unrounded values are in `tokenizer_metrics.csv`.

## Decision metric

Use **mean input tokens per aligned sentence, reported as a ratio to English**, because the parallel sentence approximately holds semantic content constant while token count maps directly to prefill work, KV occupancy, context-window consumption, and many API prices. For production, replace FLORES sentences with a stratified shadow sample and report total tokens per successful task; output length and task completion can otherwise dominate end-to-end cost.
