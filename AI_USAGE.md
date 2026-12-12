# AI Usage

## Tools used

- ChatGPT/Codex

## Assistance received

- Explained the assignment and proposed the initial repository structure.
- Created starter templates for the chronological notebook and required deliverables.
- Ran the unchanged baseline command and recorded its output in the lab notebook.
- Drafted Python tests and implementations for corrected tokenizer metrics, FLORES extraction, tokenizer comparison, and capacity arithmetic.
- Located official FLORES, XLM-R, and vLLM documentation; downloaded the public FLORES archive and XLM-R tokenizer after permission was granted.
- Calculated result tables and drafted the Part A recommendation, Part B answers, and Part C decision memo.
- Suggested experiment structure, caveats, production metrics, and falsifiable thresholds.

## Verification

Every numerical claim used in the submission was checked by running the recorded command against the supplied or downloaded data. Automated tests cover whitespace counting, aggregation, Unicode normalization, empty corpora, parallel alignment, KV arithmetic, and throughput identities. The candidate must still read and re-derive every result before the live defense; AI execution is not a substitute for personal understanding.

## Mistakes or misleading suggestions

- AI initially treated the installed `tiktoken` package as sufficient, but the first GPT-2 run still needed network access to download vocabulary data.
- AI's first hand-calculated expected values for a toy aggregation test were wrong. They were recalculated from the explicit token and word counts before implementation; the corrected test then failed for the intended missing-function reason and later passed.
- An AI-generated Python/PowerShell one-liner for formatting the summary table had quoting errors, and a second PowerShell version had an invalid pipe. Both failed visibly and were replaced with a simpler verified command; neither output was used as evidence.
- The first XLM-R command downloaded tokenizer files but did not produce the CSV before the tool session ended. The full command was rerun and only the successful 12-row output was used.
- AI proposed XLM-R as a multilingual tokenizer comparison. XLM-R is an encoder model, so its result cannot by itself justify routing a generative assistant to an XLM-R model; the final memo explicitly limits the inference to tokenizer efficiency and requires a compatible generative model quality test.
- A later AI self-review found that the first corpus extractor could hide blank alignment rows, that B3's second derivation was too algebraically dependent on the first presentation, and that Part C had not explicitly budgeted the two-week A100 allocation. Regression tests and the memos were updated before final packaging.
- Two final AI-generated artifact-comparison one-liners were invalid under PowerShell/Python quoting and array semantics. Their failures were retained in the work log; the comparison was rerun with explicit parsed fields and passed only after all actual and expected values were displayed.
