# Part C — Decision memo: choose prompt engineering for the three-week launch

**Recommendation:** choose **(c) prompt engineering only** for this launch, with a Hindi/Kannada gate and no quality claim for unreviewed languages. It is reversible and evaluable within three weeks. Keep SFT as the fallback if prompts fail; a rewriter adds a second model, serial latency, and another decode pass.

## Assumptions

- A typical turn has 500 input and 200 generated tokens; a style instruction adds 80 input tokens.
- Local generation averages at least 20 output tokens/s on the A100.
- The reviewer scores 30 outputs/hour (two minutes each).
- The existing main model can generate all six languages locally; no claim is made that an automated judge can replace native review.
- Casualness uses blinded pairwise preference plus a 1–5 score; correctness uses a fixed rubric.

## Back-of-envelope arithmetic

**Day-1 screen:** 50 prompts × 2 reviewable languages × 3 variants = **300 outputs**. At 30/hour, review takes **10 hours**. Generation is 60,000 output tokens.

**Confirmation:** baseline versus winner on 100 fresh tasks × 2 languages × 2 outputs = **400 reviews**, or **13.3 hours**. Add two hours for calibration and 4.7 for disagreements: **30 hours over three weeks**, matching capacity.

**GPU budget:** screen plus confirmation generate 140,000 output tokens. At the conservative 20 tok/s assumption, this takes **1.94 A100-hours**, under 1% of the available `14 × 24 = 336` GPU-hours. GPU capacity is not the bottleneck for prompt evaluation.

**Serving cost:** 80 prompt tokens increase the assumed turn from 700 to 780 processed tokens, **+11.4%**. A rewriter rereading and regenerating 200 tokens adds about 400 tokens before its prompt—at least **+57%**—plus serial latency.

**Why not SFT now:** 10,000 synthetic pairs need **333 reviewer-hours** at two minutes each. Even a 5% audit takes 16.7 hours, while Hindi/Kannada review cannot validate transfer to the other four languages. Reviewer coverage—not GPU time—is binding.

## Success metric

On the Hindi/Kannada confirmation set, ship only if the winner is more casual in **≥70%** of blinded comparisons per language, casualness improves **≥1.0/5**, correctness drops **≤5 percentage points**, and wrong-language output stays **<1%**. Report languages separately.

Require native review before making the same claim for Tamil, Telugu, Bengali, and Marathi; otherwise hold or label those routes experimental.

## Kill criterion

Abandon prompt-only by **end of day 3 (14 December 2026)** if no variant reaches **65% style preference** in either reviewed language or correctness falls **>5 points**. Use the remaining time for a small LoRA SFT pilot on reviewed pairs. Stop the six-language launch if four languages still lack native validation.

## Day-1 experiment

Freeze 50 tasks spanning advice, factual QA, refusals, and multi-turn chat. Generate randomized, blinded baseline and three-variant outputs at fixed decoding settings in Hindi and Kannada. Calibrate on 20 examples; score casualness, correctness, language match, and undesirable slang. Unblind only after scoring, retaining prompts, seeds, outputs, and ratings.
