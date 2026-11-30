"""Sentence-level Spearman agreement and sentence-bootstrap uncertainty.

Run ``python src/agreement.py --help`` for the command-line interface.
Undefined correlations (constant vectors or fewer than two units) are retained
as null, never replaced with zero. Overall means give sentences equal weight.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

LEVELS = ("subword", "word", "span")
ROOT = Path(__file__).resolve().parents[1]


def compute_sentence_agreement(aggregated: dict) -> list[dict]:
    """Compute all method pairs on the same ordered units at each level."""
    rows = []
    for level in LEVELS:
        data = aggregated["levels"][level]
        scores = data["scores"]
        for method_a, method_b in combinations(sorted(scores), 2):
            a = np.asarray(scores[method_a], dtype=float)
            b = np.asarray(scores[method_b], dtype=float)
            if a.ndim != 1 or b.ndim != 1 or a.shape != b.shape:
                raise ValueError("Method scores must be equally sized flat vectors")
            if len(a) != len(data["units"]):
                raise ValueError("Scores and units must have matching lengths")
            if not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):
                raise ValueError("Attribution scores must be finite")
            rho = None
            if len(a) >= 2 and np.ptp(a) > 0 and np.ptp(b) > 0:
                value = float(spearmanr(a, b).statistic)
                if np.isfinite(value):
                    rho = value
            rows.append({"sentence_id": aggregated["sentence_id"],
                         "language": aggregated["language"], "level": level,
                         "method_a": method_a, "method_b": method_b,
                         "rho": rho, "n_units": len(a)})
    return rows


def _estimate(values, n_total, rng, n_bootstrap, confidence):
    """Percentile bootstrap over independent sentences; null if no data."""
    values = np.asarray(values, dtype=float)
    result = {"mean": None, "ci_low": None, "ci_high": None,
              "n_valid": len(values), "n_total": n_total}
    if not len(values):
        return result
    result["mean"] = float(values.mean())
    if len(values) < 2:
        return result
    # Bound temporary allocations even for large sentence collections.
    means = np.empty(n_bootstrap)
    for start in range(0, n_bootstrap, 128):
        stop = min(start + 128, n_bootstrap)
        indices = rng.integers(len(values), size=(stop - start, len(values)))
        means[start:stop] = values[indices].mean(axis=1)
    alpha = (1 - confidence) / 2
    low, high = np.quantile(means, [alpha, 1 - alpha])
    result.update(ci_low=float(low), ci_high=float(high))
    return result


def summarize_agreement(rows: list[dict], n_bootstrap: int = 2000,
                        confidence: float = .95, seed: int = 42) -> dict:
    """Summarize pairs, sentence means, and matched changes per language.

    Overall sentence means include available (defined) method pairs. Changes
    use only pairs defined at both levels, average their deltas per sentence,
    then bootstrap sentences. Thus changing pair availability cannot itself
    produce a reported aggregation effect. CIs require two valid sentences.
    """
    if not isinstance(n_bootstrap, int) or n_bootstrap < 1:
        raise ValueError("n_bootstrap must be a positive integer")
    if not 0 < confidence < 1:
        raise ValueError("confidence must lie strictly between zero and one")
    rng = np.random.default_rng(seed)
    groups = defaultdict(list)
    sentences = defaultdict(dict)
    for row in rows:
        key = (row["language"], row["level"], row["method_a"], row["method_b"])
        groups[key].append(row)
        sentence = sentences[(row["language"], row["sentence_id"])]
        pair_key = (row["level"], row["method_a"], row["method_b"])
        if pair_key in sentence:
            raise ValueError("Duplicate sentence/level/method pair")
        value = row["rho"]
        if value is not None and (not np.isfinite(value) or not -1 <= value <= 1):
            raise ValueError("rho must be null or a finite correlation in [-1, 1]")
        sentence[pair_key] = value
    by_pair, overall, changes = [], [], []
    for (language, level, a, b), group in sorted(groups.items()):
        stats = _estimate([r["rho"] for r in group if r["rho"] is not None],
                          len(group), rng, n_bootstrap, confidence)
        by_pair.append(dict(language=language, level=level, method_a=a,
                            method_b=b, **stats))
    for language in sorted({key[0] for key in sentences}):
        language_sentences = [s for (lang, _), s in sentences.items() if lang == language]
        for level in LEVELS:
            means = []
            for sentence in language_sentences:
                values = [v for (lev, _, _), v in sentence.items()
                          if lev == level and v is not None]
                if values:
                    means.append(float(np.mean(values)))
            overall.append(dict(language=language, level=level,
                                **_estimate(means, len(language_sentences), rng,
                                            n_bootstrap, confidence)))
        for first, last in (("subword", "word"), ("word", "span"), ("subword", "span")):
            deltas = []
            for sentence in language_sentences:
                matched = []
                for (level, a, b), value in sentence.items():
                    other = sentence.get((last, a, b))
                    if level == first and value is not None and other is not None:
                        matched.append(other - value)
                if matched:
                    deltas.append(float(np.mean(matched)))
            changes.append(dict(language=language, from_level=first, to_level=last,
                                **_estimate(deltas, len(language_sentences), rng,
                                            n_bootstrap, confidence)))
    return {"by_pair": by_pair, "overall": overall, "changes": changes,
            "bootstrap": {"n_resamples": n_bootstrap, "confidence": confidence,
                          "seed": seed, "unit": "sentence", "interval": "percentile"}}


def analyze_directory(input_dir, *, n_bootstrap=2000, confidence=.95,
                      seed=42, max_span_words=8) -> dict:
    """Load contract JSON files, aggregate them, and return serializable results."""
    if __package__:
        from .aggregate import aggregate_sentence
    else:
        from aggregate import aggregate_sentence
    paths = sorted(Path(input_dir).glob("*.json"))
    if not paths:
        raise ValueError(f"No attribution JSON files found in {input_dir}")
    rows, seen = [], set()
    for path in paths:
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            key = (record["language"], record["sentence_id"])
            if key in seen:
                raise ValueError(f"Duplicate sentence {key}")
            seen.add(key)
            rows.extend(compute_sentence_agreement(
                aggregate_sentence(record, max_span_words=max_span_words)))
        except Exception as exc:
            raise ValueError(f"Failed to analyze {path}: {exc}") from exc
    return {"sentence_results": rows,
            "summary": summarize_agreement(rows, n_bootstrap, confidence, seed),
            "settings": {"max_span_words": max_span_words,
                         "input_dir": str(Path(input_dir).resolve())}}


def main(argv=None):
    """Write the analysis JSON consumed by report.py."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "config.yaml")
    parser.add_argument("--input-dir", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--n-bootstrap", type=int, default=2000)
    parser.add_argument("--confidence", type=float, default=.95)
    parser.add_argument("--max-span-words", type=int, default=8)
    args = parser.parse_args(argv)
    try:
        import yaml
        config = yaml.safe_load(args.config.read_text(encoding="utf-8")) or {}
        paths = config.get("paths", {})
        def configured_path(key, fallback):
            path = Path(paths.get(key, fallback))
            return path if path.is_absolute() else ROOT / path
        args.input_dir = args.input_dir or configured_path("attributions_dir", "results/attributions")
        args.output = args.output or configured_path("report_dir", "results/report") / "agreement.json"
        args.seed = args.seed if args.seed is not None else config.get("random_seed", 42)
        for protected in (args.input_dir, ROOT / "results/attributions"):
            if args.output.resolve().is_relative_to(protected.resolve()):
                raise ValueError("Output must be outside the read-only attribution directory")
        result = analyze_directory(args.input_dir, n_bootstrap=args.n_bootstrap,
                                   confidence=args.confidence, seed=args.seed,
                                   max_span_words=args.max_span_words)
    except (ValueError, ImportError, OSError) as exc:
        parser.exit(1, f"Analysis failed: {exc}\n")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
