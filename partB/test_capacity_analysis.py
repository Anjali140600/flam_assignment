import csv
from pathlib import Path

import pytest

from partB.capacity_analysis import (
    estimate_sequence_capacity,
    kv_bytes_per_token,
    output_goodput,
    output_goodput_from_reported,
    reported_total_throughput,
)


ROOT = Path(__file__).resolve().parents[1]


def load_long_batch_24():
    with (ROOT / "bench" / "bench_log.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    return next(
        row
        for row in rows
        if row["batch_size"] == "24" and row["prompt_len"] == "3584"
    )


def test_kv_bytes_per_token_is_exact():
    assert kv_bytes_per_token(28, 8, 128, 2) == 114_688


def test_decimal_gpu_budget_holds_25_full_sequences():
    result = estimate_sequence_capacity(
        gpu_bytes=24_000_000_000,
        utilization=0.92,
        parameter_count=4_200_000_000,
        weight_bytes=2,
        overhead_bytes=1_600_000_000,
        sequence_length=4096,
        kv_token_bytes=114_688,
    )

    assert result["available_kv_bytes"] == pytest.approx(12_080_000_000)
    assert result["full_sequences"] == 25
    assert result["fractional_sequences"] == pytest.approx(25.7151, rel=1e-4)


def test_reported_counter_includes_prompt_and_output_tokens():
    row = load_long_batch_24()

    assert reported_total_throughput(row) == pytest.approx(
        float(row["reported_tok_s"]), abs=0.3
    )


def test_batch_24_honest_output_goodput_has_two_matching_derivations():
    row = load_long_batch_24()
    direct = output_goodput(row)
    from_reported = output_goodput_from_reported(row)

    assert direct == pytest.approx(200.916, abs=0.001)
    assert from_reported == pytest.approx(200.990, abs=0.001)
    assert direct == pytest.approx(from_reported, rel=0.0005)
