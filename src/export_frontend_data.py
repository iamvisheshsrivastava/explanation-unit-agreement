"""Precompute aggregated (subword/word/span) results for the React frontend.

The frontend has no Python/spaCy runtime, so span aggregation (which needs
spaCy's dependency parse) must happen here, not client-side. Word-level
highlighting only needs each unit's word_index, which this exports directly --
the frontend maps word_index -> score the same way src/app.py does.

Usage:
    python src/export_frontend_data.py
"""

from __future__ import annotations

import json
from pathlib import Path

from aggregate import aggregate_sentence

ROOT = Path(__file__).resolve().parent.parent
ATTRIBUTIONS_DIR = ROOT / "results" / "attributions"
OUT_DIR = ROOT / "frontend" / "public" / "data" / "aggregated"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    index = []
    for path in sorted(ATTRIBUTIONS_DIR.glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        aggregated = aggregate_sentence(record)
        out_path = OUT_DIR / f"{record['sentence_id']}.json"
        out_path.write_text(json.dumps(aggregated, ensure_ascii=False, indent=2), encoding="utf-8")
        index.append({"sentence_id": record["sentence_id"], "language": record["language"], "text": record["text"]})
        print(f"wrote {out_path.relative_to(ROOT)}")

    index_path = OUT_DIR.parent / "index.json"
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {index_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
