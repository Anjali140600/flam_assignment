"""Extract and validate selected parallel FLORES-200 devtest languages."""

from __future__ import annotations

import argparse
from pathlib import Path
import tarfile
import unicodedata

from partA.analysis import validate_parallel


LANGUAGES = {
    "eng_Latn": "English",
    "hin_Deva": "Hindi",
    "kan_Knda": "Kannada",
    "tam_Taml": "Tamil",
    "tel_Telu": "Telugu",
    "mal_Mlym": "Malayalam",
}


def normalize_strict_lines(raw_lines: list[str], label: str) -> list[str]:
    """Normalize aligned corpus rows without silently dropping any row."""
    normalized = []
    for row_number, raw in enumerate(raw_lines, start=1):
        line = unicodedata.normalize("NFC", raw.strip())
        if not line:
            raise ValueError(f"{label} contains a blank line at row {row_number}")
        normalized.append(line)
    if not normalized:
        raise ValueError(f"{label} contains no sentences")
    return normalized


def validate_corpus_dir(directory: Path, language_codes: list[str]) -> dict[str, int]:
    corpora = {}
    for code in language_codes:
        path = directory / f"{code}.txt"
        if not path.exists():
            raise ValueError(f"missing corpus file: {path}")
        raw_lines = path.read_text(encoding="utf-8").splitlines()
        clean_lines = normalize_strict_lines(raw_lines, str(path))
        corpora[code] = clean_lines
    sentence_count = validate_parallel(corpora)
    return {
        "languages": len(corpora),
        "sentences_per_language": sentence_count,
        "total_sentences": sentence_count * len(corpora),
    }


def extract_selected(archive: Path, output_dir: Path) -> dict[str, int]:
    output_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:gz") as bundle:
        members = {member.name.lstrip("./"): member for member in bundle.getmembers()}
        for code in LANGUAGES:
            member_name = f"flores200_dataset/devtest/{code}.devtest"
            if member_name not in members:
                raise ValueError(f"archive is missing {member_name}")
            extracted = bundle.extractfile(members[member_name])
            if extracted is None:
                raise ValueError(f"could not read {member_name}")
            lines = normalize_strict_lines(
                extracted.read().decode("utf-8").splitlines(), member_name
            )
            (output_dir / f"{code}.txt").write_text(
                "\n".join(lines) + "\n", encoding="utf-8"
            )
    return validate_corpus_dir(output_dir, list(LANGUAGES))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(extract_selected(args.archive, args.output))


if __name__ == "__main__":
    main()
