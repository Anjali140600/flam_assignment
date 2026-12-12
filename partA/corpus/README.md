# Multilingual evaluation corpus

## Source and composition

This audit uses the public **FLORES-200 devtest** split released with Meta's No Language Left Behind work. FLORES-200 is a many-way parallel translation benchmark; its official description reports 842 source web articles and 3,001 sentences across dev, devtest, and hidden test splits, averaging about 21 words per sentence. The selected devtest split contains **1,012 aligned sentences per language**.

Sources:

- Dataset documentation and license: https://github.com/facebookresearch/flores/tree/main/flores200
- NLLB paper/citation: https://aclanthology.org/2022.tacl-1.30/
- Current FLORES+ stewardship: https://huggingface.co/datasets/openlanguagedata/flores_plus

Selected languages:

| code | language | family/script role |
|---|---|---|
| `eng_Latn` | English | required baseline |
| `hin_Deva` | Hindi | required Indic language |
| `kan_Knda` | Kannada | Dravidian |
| `tam_Taml` | Tamil | Dravidian |
| `tel_Telu` | Telugu | Dravidian |
| `mal_Mlym` | Malayalam | Dravidian |

The six files contain 6,072 language-sentence records in total. Archive SHA-256 at preparation time: `B8B0B76783024B85797E5CC75064EB83FC5288B41E9654DABC7BE6AE944011F6`.

## Preparation and validation

The source archive was downloaded from `https://tinyurl.com/flores200dataset`. Reproduce extraction with:

```powershell
python -m partA.prepare_corpus --archive partA/corpus/flores200_dataset.tar.gz --output partA/corpus/flores200_devtest
```

`prepare_corpus.py` extracts only the six selected devtest files, strips outer whitespace, applies NFC normalization, rejects blank lines, and verifies equal line counts. It produced:

```text
{'languages': 6, 'sentences_per_language': 1012, 'total_sentences': 6072}
```

No deduplication, lowercasing, tokenization, or sentence reordering was applied.

## What this corpus cannot tell us

FLORES measures tokenizer behavior on professionally translated, mostly informational web text; the original English material comes from sources such as Wikinews, Wikijunior, and Wikivoyage. It is not representative of casual assistant conversations, code-mixing, spelling variation, named entities, or short production prompts. Translation choices can also change sentence length even when meaning is aligned. The 1,012 sentences give a much better directional comparison than the supplied ten-line toys, but they do not estimate a production traffic distribution. A launch decision still needs production shadow metrics stratified by language and request type.
