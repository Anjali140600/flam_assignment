"""Measure each legacy metric choice independently on the supplied toy corpus."""

from __future__ import annotations

import json
from pathlib import Path
import random

import tiktoken

from partA.analysis import audit_metric_variants, normalize_lines


ROOT = Path(__file__).resolve().parents[2]


def read_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def main() -> None:
    encode = tiktoken.get_encoding("gpt2").encode
    results = {}
    for language in ("eng", "hin"):
        raw_lines = read_lines(ROOT / "corpus_sample" / f"{language}_sample.txt")
        metrics = audit_metric_variants(raw_lines, encode)
        metrics["nfc_changed_lines"] = sum(
            raw.strip() != clean for raw, clean in zip(raw_lines, normalize_lines(raw_lines))
        )
        results[language] = metrics

    before = encode("A deterministic tokenizer check.")
    random.seed(999_999)
    after = encode("A deterministic tokenizer check.")
    results["random_seed_probe"] = {
        "token_ids_before_reseed": before,
        "token_ids_after_reseed": after,
        "identical": before == after,
    }

    results["ratios"] = {
        name: results["hin"][name] / results["eng"][name]
        for name in (
            "legacy_macro_literal_space_lower",
            "macro_whitespace_lower",
            "micro_whitespace_lower",
            "micro_whitespace_preserve_case",
        )
    }
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
