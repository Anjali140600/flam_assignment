"""Reproducible calculations for the supplied serving benchmark."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path


def kv_bytes_per_token(
    layers: int, kv_heads: int, head_dim: int, bytes_per_value: int
) -> int:
    return layers * 2 * kv_heads * head_dim * bytes_per_value


def estimate_sequence_capacity(
    *,
    gpu_bytes: int,
    utilization: float,
    parameter_count: int,
    weight_bytes: int,
    overhead_bytes: int,
    sequence_length: int,
    kv_token_bytes: int,
) -> dict[str, float | int]:
    available_kv_bytes = (
        gpu_bytes * utilization
        - parameter_count * weight_bytes
        - overhead_bytes
    )
    bytes_per_sequence = sequence_length * kv_token_bytes
    fractional_sequences = available_kv_bytes / bytes_per_sequence
    return {
        "available_kv_bytes": available_kv_bytes,
        "bytes_per_sequence": bytes_per_sequence,
        "fractional_sequences": fractional_sequences,
        "full_sequences": math.floor(fractional_sequences),
    }


def reported_total_throughput(row: dict[str, str]) -> float:
    total_tokens = int(row["num_requests"]) * (
        int(row["prompt_len"]) + int(row["gen_len"])
    )
    return total_tokens / float(row["wall_clock_s"])


def output_goodput(row: dict[str, str]) -> float:
    output_tokens = int(row["num_requests"]) * int(row["gen_len"])
    return output_tokens / float(row["wall_clock_s"])


def output_goodput_from_reported(row: dict[str, str]) -> float:
    """Remove measured prompt-token throughput from the reported total counter."""
    prompt_throughput = (
        int(row["num_requests"])
        * int(row["prompt_len"])
        / float(row["wall_clock_s"])
    )
    return float(row["reported_tok_s"]) - prompt_throughput


def analyze_log(path: Path) -> dict[str, object]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    long_rows = [row for row in rows if row["prompt_len"] == "3584"]
    batch24 = next(row for row in long_rows if row["batch_size"] == "24")
    batch48 = next(row for row in long_rows if row["batch_size"] == "48")
    direct_goodput = output_goodput(batch24)
    counter_goodput = output_goodput_from_reported(batch24)
    current_48_goodput = output_goodput(batch48)
    predicted_two_wave_wall_s = 2 * float(batch24["wall_clock_s"])
    predicted_capped_goodput = (
        int(batch48["num_requests"]) * int(batch48["gen_len"])
        / predicted_two_wave_wall_s
    )
    return {
        "batch24": {
            "reported_total_tok_s": float(batch24["reported_tok_s"]),
            "rederived_total_tok_s": reported_total_throughput(batch24),
            "output_goodput_direct_tok_s": direct_goodput,
            "output_goodput_from_reported_tok_s": counter_goodput,
            "kv_cache_util": float(batch24["kv_cache_util"]),
            "preempted_seqs": int(batch24["preempted_seqs"]),
        },
        "batch48": {
            "current_output_goodput_tok_s": current_48_goodput,
            "current_wall_s": float(batch48["wall_clock_s"]),
            "preempted_seqs": int(batch48["preempted_seqs"]),
        },
        "cap_at_24_prediction": {
            "two_wave_wall_s": predicted_two_wave_wall_s,
            "output_goodput_tok_s": predicted_capped_goodput,
            "goodput_change_percent": 100
            * (predicted_capped_goodput / current_48_goodput - 1),
            "wall_time_change_percent": 100
            * (predicted_two_wave_wall_s / float(batch48["wall_clock_s"]) - 1),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", type=Path, required=True)
    args = parser.parse_args()
    token_bytes = kv_bytes_per_token(28, 8, 128, 2)
    capacity = estimate_sequence_capacity(
        gpu_bytes=24_000_000_000,
        utilization=0.92,
        parameter_count=4_200_000_000,
        weight_bytes=2,
        overhead_bytes=1_600_000_000,
        sequence_length=4096,
        kv_token_bytes=token_bytes,
    )
    print(
        json.dumps(
            {
                "kv_bytes_per_token": token_bytes,
                "capacity": capacity,
                "log": analyze_log(args.log),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
