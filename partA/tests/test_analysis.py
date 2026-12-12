import unicodedata

import pytest

from partA.analysis import analyze_lines, audit_metric_variants, normalize_lines, validate_parallel
from partA.prepare_corpus import normalize_strict_lines, validate_corpus_dir
from partA.run_analysis import analyze_corpora


def whitespace_encoder(text: str) -> list[str]:
    return text.split()


def nonspace_character_encoder(text: str) -> list[str]:
    return [char for char in text if not char.isspace()]


def test_repeated_whitespace_does_not_create_empty_words():
    metrics = analyze_lines(["books  in cupboard"], whitespace_encoder)

    assert metrics["words"] == 3
    assert metrics["tokens"] == 3
    assert metrics["tokens_per_word"] == pytest.approx(1.0)


def test_corpus_weighted_ratio_differs_from_mean_of_line_ratios():
    metrics = analyze_lines(["a", "bbbb c"], nonspace_character_encoder)

    assert metrics["tokens_per_word"] == pytest.approx(2.0)
    assert metrics["macro_line_tokens_per_word"] == pytest.approx(1.75)


def test_normalize_lines_uses_nfc_and_preserves_case():
    decomposed = "Cafe\u0301"

    assert normalize_lines([decomposed]) == [unicodedata.normalize("NFC", decomposed)]
    assert normalize_lines([decomposed])[0].startswith("C")


def test_empty_corpus_has_clear_error():
    with pytest.raises(ValueError, match="no non-empty lines"):
        analyze_lines(["", "   "], whitespace_encoder)


def test_parallel_corpora_must_have_equal_sentence_counts():
    with pytest.raises(ValueError, match="same number of sentences"):
        validate_parallel({"eng": ["one", "two"], "hin": ["एक"]})


def test_parallel_corpora_accept_aligned_nonempty_inputs():
    assert validate_parallel({"eng": ["one", "two"], "hin": ["एक", "दो"]}) == 2


def test_audit_variants_isolate_each_metric_choice():
    metrics = audit_metric_variants(["A  b", "CCC d e"], nonspace_character_encoder)

    assert metrics["legacy_macro_literal_space_lower"] == pytest.approx(7 / 6)
    assert metrics["macro_whitespace_lower"] == pytest.approx(4 / 3)
    assert metrics["micro_whitespace_lower"] == pytest.approx(1.4)
    assert metrics["micro_whitespace_preserve_case"] == pytest.approx(1.4)


def test_validate_corpus_dir_requires_equal_nonempty_files(tmp_path):
    (tmp_path / "eng_Latn.txt").write_text("one\ntwo\n", encoding="utf-8")
    (tmp_path / "hin_Deva.txt").write_text("एक\n", encoding="utf-8")

    with pytest.raises(ValueError, match="same number of sentences"):
        validate_corpus_dir(tmp_path, ["eng_Latn", "hin_Deva"])


def test_strict_corpus_normalization_rejects_blank_alignment_rows():
    with pytest.raises(ValueError, match="blank line at row 2"):
        normalize_strict_lines(["one", "   ", "two"], "synthetic.devtest")


def test_validate_corpus_dir_returns_counts(tmp_path):
    (tmp_path / "eng_Latn.txt").write_text("one\ntwo\n", encoding="utf-8")
    (tmp_path / "hin_Deva.txt").write_text("एक\nदो\n", encoding="utf-8")

    assert validate_corpus_dir(tmp_path, ["eng_Latn", "hin_Deva"]) == {
        "languages": 2,
        "sentences_per_language": 2,
        "total_sentences": 4,
    }


def test_analyze_corpora_uses_same_parallel_sentences_for_every_tokenizer():
    corpora = {"eng_Latn": ["a b", "c"], "hin_Deva": ["एक दो", "तीन"]}
    tokenizers = {
        "words": whitespace_encoder,
        "characters": nonspace_character_encoder,
    }

    rows = analyze_corpora(corpora, tokenizers)

    assert len(rows) == 4
    assert {(row["tokenizer"], row["language"]) for row in rows} == {
        ("words", "eng_Latn"),
        ("words", "hin_Deva"),
        ("characters", "eng_Latn"),
        ("characters", "hin_Deva"),
    }
    assert all(row["sentences"] == 2 for row in rows)
