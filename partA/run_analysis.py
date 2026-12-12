"""Run corrected multilingual tokenizer metrics on aligned corpora."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Callable, Sequence

from partA.analysis import analyze_lines, validate_parallel
from partA.prepare_corpus import LANGUAGES, normalize_strict_lines


Encoder = Callable[[str], Sequence[object]]


def load_tokenizer(spec: str) -> Encoder:
    if spec.startswith("hf:"):
        from transformers import AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(spec[3:], use_fast=True)
        return lambda text: tokenizer.encode(text, add_special_tokens=False)

    import tiktoken

    return tiktoken.get_encoding(spec).encode


def load_corpora(corpus_dir: Path) -> dict[str, list[str]]:
    corpora = {
        code: normalize_strict_lines(
            (corpus_dir / f"{code}.txt").read_text(encoding="utf-8").splitlines(),
            str(corpus_dir / f"{code}.txt"),
        )
        for code in LANGUAGES
    }
    validate_parallel(corpora)
    return corpora


def analyze_corpora(
    corpora: dict[str, list[str]], tokenizers: dict[str, Encoder]
) -> list[dict[str, float | int | str]]:
    validate_parallel(corpora)
    rows = []
    for tokenizer_name, encode in tokenizers.items():
        for language, lines in corpora.items():
            row: dict[str, float | int | str] = {
                "tokenizer": tokenizer_name,
                "language": language,
            }
            row.update(analyze_lines(lines, encode))
            rows.append(row)
    return rows


def write_csv(rows: list[dict[str, object]], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--tokenizer", action="append", required=True)
    args = parser.parse_args()

    corpora = load_corpora(args.corpus_dir)
    tokenizers = {spec: load_tokenizer(spec) for spec in args.tokenizer}
    rows = analyze_corpora(corpora, tokenizers)
    write_csv(rows, args.output)
    print(f"wrote {len(rows)} rows to {args.output}")


if __name__ == "__main__":
    main()
