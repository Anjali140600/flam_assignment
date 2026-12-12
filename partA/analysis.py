"""Correct, auditable aggregate metrics for multilingual tokenizer comparisons."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
import unicodedata

import regex


Encoder = Callable[[str], Sequence[object]]


def normalize_lines(lines: Iterable[str]) -> list[str]:
    """Return non-empty, NFC-normalized lines without changing case."""
    normalized = []
    for raw in lines:
        line = unicodedata.normalize("NFC", raw.strip())
        if line:
            normalized.append(line)
    return normalized


def analyze_lines(lines: Iterable[str], encode: Encoder) -> dict[str, float | int]:
    """Compute corpus-weighted counts plus the legacy macro line average."""
    clean_lines = normalize_lines(lines)
    if not clean_lines:
        raise ValueError("corpus contains no non-empty lines")

    tokens = 0
    words = 0
    graphemes = 0
    utf8_bytes = 0
    line_ratios = []

    for line in clean_lines:
        line_tokens = len(encode(line))
        line_words = len(line.split())
        if line_words == 0:
            continue
        tokens += line_tokens
        words += line_words
        graphemes += sum(not cluster.isspace() for cluster in regex.findall(r"\X", line))
        utf8_bytes += len(line.encode("utf-8"))
        line_ratios.append(line_tokens / line_words)

    return {
        "sentences": len(clean_lines),
        "tokens": tokens,
        "words": words,
        "graphemes": graphemes,
        "utf8_bytes": utf8_bytes,
        "tokens_per_sentence": tokens / len(clean_lines),
        "tokens_per_word": tokens / words,
        "tokens_per_grapheme": tokens / graphemes,
        "tokens_per_utf8_byte": tokens / utf8_bytes,
        "macro_line_tokens_per_word": sum(line_ratios) / len(line_ratios),
    }


def audit_metric_variants(lines: Iterable[str], encode: Encoder) -> dict[str, float]:
    """Change one legacy metric choice at a time for before/after evidence."""
    clean_lines = normalize_lines(lines)
    if not clean_lines:
        raise ValueError("corpus contains no non-empty lines")

    legacy_line_ratios = []
    fixed_line_ratios = []
    lower_tokens = 0
    preserved_tokens = 0
    whitespace_words = 0

    for line in clean_lines:
        lower_line = line.lower()
        lower_count = len(encode(lower_line))
        word_count = len(lower_line.split())
        legacy_line_ratios.append(lower_count / len(lower_line.split(" ")))
        fixed_line_ratios.append(lower_count / word_count)
        lower_tokens += lower_count
        preserved_tokens += len(encode(line))
        whitespace_words += word_count

    return {
        "legacy_macro_literal_space_lower": sum(legacy_line_ratios) / len(legacy_line_ratios),
        "macro_whitespace_lower": sum(fixed_line_ratios) / len(fixed_line_ratios),
        "micro_whitespace_lower": lower_tokens / whitespace_words,
        "micro_whitespace_preserve_case": preserved_tokens / whitespace_words,
    }


def validate_parallel(corpora: dict[str, Sequence[str]]) -> int:
    """Validate that each language has the same positive sentence count."""
    if not corpora:
        raise ValueError("no corpora provided")
    counts = {language: len(lines) for language, lines in corpora.items()}
    if not counts or 0 in counts.values():
        raise ValueError("parallel corpora must contain non-empty sentences")
    if len(set(counts.values())) != 1:
        raise ValueError(f"parallel corpora must have the same number of sentences: {counts}")
    return next(iter(counts.values()))
