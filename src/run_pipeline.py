"""Entry point for Claude's half: run attribution extraction over all sentences.

Usage:
    python src/run_pipeline.py

Reads config.yaml, loads sentences from data/sentences/<lang>.txt, computes
subword-level attributions for each, and writes one JSON file per sentence
into results/attributions/ following the contract in INTERFACES.md.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

import yaml

from attribution import compute_attributions_for_sentence, load_model

REPO_ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    config = yaml.safe_load((REPO_ROOT / "config.yaml").read_text(encoding="utf-8"))

    model_name = config["model_name"]
    languages = config["languages"]
    n_per_lang = config["n_sentences_per_language"]
    seed = config["random_seed"]

    sentences_dir = REPO_ROOT / config["paths"]["sentences_dir"]
    attributions_dir = REPO_ROOT / config["paths"]["attributions_dir"]
    attributions_dir.mkdir(parents=True, exist_ok=True)

    print(f"Loading model {model_name} ...")
    tokenizer, model = load_model(model_name)

    for lang in languages:
        sentence_file = sentences_dir / f"{lang}.txt"
        lines = [l.strip() for l in sentence_file.read_text(encoding="utf-8").splitlines() if l.strip()]
        lines = lines[:n_per_lang]

        rng = random.Random(seed)
        print(f"Processing {len(lines)} sentences for language '{lang}'")

        for idx, text in enumerate(lines, start=1):
            sentence_id = f"{lang}_{idx:04d}"
            try:
                result = compute_attributions_for_sentence(
                    text=text,
                    language=lang,
                    sentence_id=sentence_id,
                    tokenizer=tokenizer,
                    model=model,
                    rng=rng,
                )
            except Exception as exc:  # noqa: BLE001 - skip a bad sentence, keep the run going
                print(f"  skipped {sentence_id}: {exc}")
                continue

            out_path = attributions_dir / f"{sentence_id}.json"
            out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"  wrote {out_path.relative_to(REPO_ROOT)}")

    print("Done. ChatGPT's half (src/aggregate.py, src/agreement.py, src/report.py) "
          "can now read results/attributions/*.json")


if __name__ == "__main__":
    main()
