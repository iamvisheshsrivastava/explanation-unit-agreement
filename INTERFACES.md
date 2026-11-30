# Interface contract

This project is split into two independent halves that only talk to each other
through ONE file format: the subword-attribution JSON described below.
As long as both sides produce/consume exactly this format, the two halves can
be built in parallel with zero merge conflicts.

## Split of ownership

- **Claude (me) builds:** `src/attribution.py` + `src/run_pipeline.py`
  - Loads sentences, runs the masked language model, computes subword-level
    attribution scores with 3 methods (gradient saliency, Integrated Gradients,
    perturbation), and writes one JSON file per sentence into `results/attributions/`.

- **ChatGPT builds:** `src/aggregate.py` + `src/agreement.py` + `src/report.py`
  - Reads the JSON files from `results/attributions/`, aggregates subword
    scores to word-level and syntactic-span-level, computes agreement
    (rank correlation) between the 3 methods at each level, and produces
    plots + a markdown summary into `results/report/`.

Nobody touches a file outside their own half. If something in the contract
below needs to change, change this file first, in a message to both.

## The JSON contract: `results/attributions/<sentence_id>.json`

```json
{
  "sentence_id": "en_0001",
  "language": "en",
  "text": "The cat that chased the mouse was hungry .",
  "masked_word_index": 7,
  "tokens": [
    {"subword": "The",   "word_index": 0},
    {"subword": "cat",   "word_index": 1},
    {"subword": "that",  "word_index": 2},
    {"subword": "chas",  "word_index": 3},
    {"subword": "##ed",  "word_index": 3},
    {"subword": "the",   "word_index": 4},
    {"subword": "mouse", "word_index": 5},
    {"subword": "was",   "word_index": 6}
  ],
  "scores": {
    "gradient_saliency":   [0.12, 0.34, 0.01, 0.22, 0.19, 0.02, 0.41, 0.05],
    "integrated_gradients":[0.10, 0.30, 0.02, 0.25, 0.21, 0.03, 0.38, 0.04],
    "perturbation":        [0.08, 0.28, 0.00, 0.19, 0.17, 0.01, 0.44, 0.03]
  }
}
```

Rules that make this contract unambiguous:

- `tokens` is the full subword tokenization of the sentence EXCLUDING the
  masked word itself (the word being predicted is never in this list).
- `word_index` groups subwords that belong to the same whitespace word
  (e.g. "chas" + "##ed" both get word_index 3). This is ALL ChatGPT's side
  needs to build word-level aggregation — it never needs to know about the
  tokenizer internals.
- `scores.<method>` is a flat list of floats, same length and same order as
  `tokens`. One score per subword, per method.
- `masked_word_index` is the word_index of the word that was masked/predicted
  (not included in `tokens`), kept for reference in the report.
- File naming: `<lang>_<4-digit-id>.json`, e.g. `en_0001.json`, `de_0001.json`.
- Syntactic spans are NOT in this file — ChatGPT's side computes those itself
  by running spaCy on `text` (so it owns the span logic end to end; the
  word_index values are what let it map subword scores onto whatever spans
  it finds).

## Shared config (don't duplicate, both sides read this)

`config.yaml` at repo root defines: model name, languages, number of
sentences per language, random seed. Both sides read it, neither side edits
the other's section.
