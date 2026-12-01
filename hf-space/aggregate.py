"""Sum attribution scores into whitespace words and short syntactic spans.

Spans are deduplicated noun chunks and contiguous verb dependency subtrees,
limited to 2--8 whitespace words by default. They may overlap; they are not a
partition of the sentence. The masked word contributes no score. Parsing uses
the original text (including the target), and is shared by every method.
"""

from __future__ import annotations

import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import re


MODELS = {"en": "en_core_web_sm", "de": "de_core_news_sm"}


def validate_record(record: dict) -> None:
    """Reject malformed alignment and nonfinite scores before aggregation."""
    if record.get("language") not in MODELS:
        raise ValueError("language must be 'en' or 'de'")
    if not isinstance(record.get("sentence_id"), str):
        raise ValueError("sentence_id must be a string")
    if not isinstance(record.get("text"), str):
        raise ValueError("text must be a string")
    words = record["text"].split()
    masked = record.get("masked_word_index")
    if type(masked) is not int or not 0 <= masked < len(words):
        raise ValueError("masked_word_index must index a whitespace word")
    tokens = record.get("tokens")
    if not isinstance(tokens, list):
        raise ValueError("tokens must be a list")
    for token in tokens:
        index = token.get("word_index")
        if (type(index) is not int or not 0 <= index < len(words)
                or index == masked or not isinstance(token.get("subword"), str)):
            raise ValueError("invalid token word_index/subword (or masked token present)")
    scores = record.get("scores")
    if not isinstance(scores, dict) or len(scores) < 2:
        raise ValueError("scores must contain at least two attribution methods")
    for method, values in scores.items():
        if not isinstance(values, list) or len(values) != len(tokens):
            raise ValueError(f"{method}: scores must align with tokens")
        if any(isinstance(v, bool) or not isinstance(v, (int, float))
               or not math.isfinite(v) for v in values):
            raise ValueError(f"{method}: scores must be finite numbers")


def aggregate_words(record: dict) -> dict:
    """Return sorted word indices and method vectors, summing signed scores."""
    validate_record(record)
    indices = sorted({t["word_index"] for t in record["tokens"]})
    positions = {index: pos for pos, index in enumerate(indices)}
    scores = {}
    for method, values in record["scores"].items():
        grouped = [0.0] * len(indices)
        for token, value in zip(record["tokens"], values):
            grouped[positions[token["word_index"]]] += value
        scores[method] = grouped
    return {"units": indices, "scores": scores}


@lru_cache(maxsize=2)
def load_parser(language: str):
    """Load and cache the language's spaCy parser; never download implicitly."""
    import spacy

    model = MODELS[language]
    try:
        return spacy.load(model)
    except OSError as exc:
        raise RuntimeError(
            f"Missing spaCy model: run python -m spacy download {model}"
        ) from exc


def extract_spans(text: str, language: str, nlp=None,
                  max_span_words: int = 8) -> list[dict]:
    """Map noun chunks and contiguous verb subtrees to whitespace indices.

    Any spaCy token overlap includes its entire whitespace word. Discontinuous
    subtrees are omitted rather than filling gaps (particularly in German).
    Singleton and overlong spans are omitted, and identical word sets collapse.
    """
    if max_span_words < 2:
        raise ValueError("max_span_words must be at least 2")
    doc = (nlp if nlp is not None else load_parser(language))(text)
    offsets = [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]
    candidates = [(chunk.start_char, chunk.end_char, "noun_chunk")
                  for chunk in doc.noun_chunks]
    for token in doc:
        if token.pos_ not in {"VERB", "AUX"}:
            continue
        subtree = sorted(token.subtree, key=lambda t: t.i)
        if subtree and subtree[-1].i - subtree[0].i + 1 == len(subtree):
            candidates.append((subtree[0].idx,
                               subtree[-1].idx + len(subtree[-1].text),
                               "verb_subtree"))
    unique = {}
    for start, end, kind in candidates:
        indices = tuple(i for i, (a, b) in enumerate(offsets)
                        if a < end and b > start)
        if 2 <= len(indices) <= max_span_words:
            if indices not in unique:
                a, b = offsets[indices[0]][0], offsets[indices[-1]][1]
                unique[indices] = {"word_indices": list(indices),
                                   "text": text[a:b], "kinds": []}
            if kind not in unique[indices]["kinds"]:
                unique[indices]["kinds"].append(kind)
    return [unique[key] for key in sorted(unique)]


def aggregate_spans(record: dict, word_level: dict | None = None,
                    nlp=None, max_span_words: int = 8) -> dict:
    """Sum available word scores in each span, retaining effective indices.

    Spans containing fewer than two scored words are omitted, so a target-only
    span cannot introduce an artificial shared zero into the correlations.
    Spans with the same effective indices are deduplicated after target removal.
    """
    words = aggregate_words(record) if word_level is None else word_level
    positions = {index: pos for pos, index in enumerate(words["units"])}
    units, seen = [], set()
    for span in extract_spans(record["text"], record["language"], nlp,
                              max_span_words):
        effective = tuple(i for i in span["word_indices"] if i in positions)
        if len(effective) < 2 or effective in seen:
            continue
        seen.add(effective)
        units.append({**span, "scored_word_indices": list(effective)})
    scores = {method: [sum(values[positions[i]]
                           for i in span["scored_word_indices"])
                       for span in units]
              for method, values in words["scores"].items()}
    return {"units": units, "scores": scores}


def aggregate_sentence(record: dict, nlp=None, max_span_words: int = 8) -> dict:
    """Build aligned subword, word, and span vectors for every method."""
    words = aggregate_words(record)
    return {"sentence_id": record["sentence_id"], "language": record["language"],
            "levels": {"subword": {"units": record["tokens"],
                                    "scores": record["scores"]},
                       "word": words,
                       "span": aggregate_spans(record, words, nlp,
                                               max_span_words)}}


def main() -> None:
    """Aggregate a single attribution JSON and print or write its result."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--max-span-words", type=int, default=8)
    args = parser.parse_args()
    result = aggregate_sentence(json.loads(args.input.read_text(encoding="utf-8")),
                                max_span_words=args.max_span_words)
    serialized = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)
    if args.output:
        if args.output.resolve() == args.input.resolve():
            parser.error("output must not overwrite the input attribution file")
        protected = Path(__file__).resolve().parents[1] / "results/attributions"
        if args.output.resolve().is_relative_to(protected.resolve()):
            parser.error("output must not be within results/attributions")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized + "\n", encoding="utf-8")
    else:
        print(serialized)


if __name__ == "__main__":
    main()
