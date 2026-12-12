# Part B — Capacity reconciliation

Reproduce all calculations:

```powershell
python -m pytest partB/test_capacity_analysis.py -q
python -m partB.capacity_analysis --log bench/bench_log.csv
```

## B1 — KV-cache size and concurrency

For each token, each layer stores both a key and a value for every KV head:

```text
KV bytes/token
= 28 layers × 2 (K,V) × 8 KV heads × 128 head_dim × 2 bytes/fp16
= 114,688 bytes = 112 KiB exactly
```

A full 4096-token sequence therefore needs:

```text
114,688 × 4,096 = 469,762,048 bytes ≈ 469.76 MB
```

Using decimal bytes, matching the GPU vendor's 24 GB label:

```text
managed GPU budget = 24.0 GB × 0.92                   = 22.08 GB
fp16 weights       = 4.2 billion × 2 bytes           =  8.40 GB
runtime overhead                                          =  1.60 GB
KV budget          = 22.08 − 8.40 − 1.60             = 12.08 GB
capacity           = 12,080,000,000 / 469,762,048    = 25.715
```

Prediction: **25 complete 4096-token sequences**, with allocator/block rounding possibly reducing the usable number. The log agrees: batch 24 long-context reaches 0.93 KV utilization with no preemption; extrapolating `24 / 0.93 = 25.81` sequences is close to 25.715. Batch 32 cannot reside simultaneously, reaches 0.97 utilization, and preempts seven sequences.

## B2 — long-context throughput anomaly

Naive scaling breaks after batch 24:

| batch | reported tok/s | KV util | preempted seqs | TTFT p50 | e2e p95 |
|---:|---:|---:|---:|---:|---:|
| 16 | 1311.4 | 0.62 | 0 | 498.3 ms | 54.60 s |
| 24 | 1607.4 | 0.93 | 0 | 500.5 ms | 69.22 s |
| 32 | 1384.0 | 0.97 | 7 | 636.9 ms | 97.47 s |
| 48 | 1298.5 | 0.97 | 23 | 955.4 ms | 105.43 s |

At batch 32 and 48, the 4096-token sequences exceed the approximately 25-sequence KV capacity. The scheduler preempts sequences and must later resume/recompute them, so reported throughput falls 13.9% at batch 32 and 19.2% at batch 48 versus batch 24 while latency rises.

**Change:** set the long-context route's maximum running sequences to 24 and queue overflow. For 48 simultaneous requests, two batch-24 waves predict `2 × 61.16 = 122.32 s`, versus the observed 151.41 s. Generated-token goodput predicts **200.92 tok/s rather than 162.31 tok/s: +23.8%**, with wall time down 19.2%. This assumes two waves reproduce the batch-24 row and excludes queueing-policy overhead; validate in a new run.

An alternative worth testing later is fp8 KV cache, which would approximately double KV token capacity, but it requires a quality/numerical validation not present in this log.

## B3 — counter misreading and honest goodput

`reported_tok_s` counts **prompt plus generated tokens**, not generated tokens. For long batch 24:

```text
24 × (3,584 prompt + 512 generated) / 61.16 s
= 1,607.325 total processed tok/s ≈ reported 1,607.4
```

Honest generated-token goodput, derivation 1:

```text
24 × 512 / 61.16 = 200.916 generated tok/s
```

Independent derivation 2:

```text
reported total throughput − prompt throughput
= 1,607.4 − (24 × 3,584 / 61.16)
= 200.991 generated tok/s
```

The 0.075 tok/s difference from the direct 200.916 result is consistent with `reported_tok_s` being rounded to one decimal place. The two derivations use independent logged quantities: generated-token count plus wall time, and the reported total counter minus prompt throughput. The report should have said: longer prompts raise **total token-processing throughput** because the counter includes prefill tokens; they do not prove faster decoding. Long-context total throughput peaks at batch 24, then falls under KV pressure. Batch 48 actually delivers only `48×512/151.41 = 162.31` generated tok/s, not approximately 3,200 tok/s.

## B4 — confirming metric

Pull the serving engine's cumulative preemption counter—named `vllm:num_preemptions_total` in relevant vLLM releases (newer documentation may expose `vllm:num_preemptions`)—and record its delta for each isolated run. The vLLM metrics documentation defines this as cumulative engine preemptions: https://docs.vllm.ai/en/latest/usage/metrics/. I expect a delta of **0** through long batch 24, approximately **7** at batch 32, and approximately **23** at batch 48, matching `preempted_seqs`. A rising counter exactly where KV utilization plateaus near 0.97 would confirm scheduler preemption under KV pressure; a zero delta would falsify this mechanism and require checking queueing or another bottleneck.
