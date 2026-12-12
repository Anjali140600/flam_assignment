# Tokenizer routing recommendation

**To:** Product and serving leadership  
**Subject:** Replace the “Hindi costs 6x” conclusion with content-matched measurements

## Corrected headline

The old 5.89x Hindi/English figure is reproducible but not decision-grade: it uses ten non-parallel sentences, counts repeated spaces as words, averages per-line ratios, lowercases input, and compares a denominator that does not hold meaning constant.

On 1,012 aligned FLORES-200 devtest sentences per language, GPT-2 uses **7.42x** as many tokens for Hindi as English and **12.97–15.54x** for the four Dravidian languages. With multilingual XLM-R, the same content requires only **1.25x** as many tokens for Hindi and **1.32–1.38x** for Kannada, Tamil, Telugu, and Malayalam. These are input-token ratios per aligned sentence; full counts and three diagnostic denominators are in `results/tokenizer_metrics.csv`.

## Recommendation

Do **not** budget a universal 6x Indic multiplier and do not route based on script alone. First benchmark the tokenizer attached to each actual serving model on representative production prompts. If model quality is acceptable, prefer a multilingual/Indic-efficient model-tokenizer path for these languages: this experiment reduces the relative input-token penalty from 7–16x under GPT-2 to about 1.3x under XLM-R. Tokenizers cannot normally be swapped independently of model training, so this is a model-route decision, not a request-time tokenizer replacement.

Use **tokens per equivalent successful task** as the capacity and cost KPI. Until task-level production data exists, use tokens per aligned sentence relative to English—not tokens per whitespace word.

## Biggest caveat

FLORES is professionally translated informational web text, not casual assistant traffic. It misses code-mixing, spelling variation, short chat turns, named entities, and production output-length behavior. XLM-R is also an encoder tokenizer comparison, not evidence that an XLM-R model can replace the product’s generative model. The measured direction is strong; the deployment choice still requires quality and latency evaluation of a compatible generative model.

## Production guardrail

Monitor **total input plus generated tokens per successful conversation turn, by detected language and route**, normalized against a matched English task cohort. Alert if a language’s seven-day median ratio exceeds the launch estimate by 25% or if task success falls by more than 5 percentage points. This catches domain shift, routing errors, unexpectedly long replies, and tokenizer behavior that the static corpus cannot represent.
