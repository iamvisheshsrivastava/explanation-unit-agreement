"""Live inference API for the explanation-unit-agreement study.

Lets a visitor type any English or German sentence and see the same three
attribution methods (gradient saliency, Integrated Gradients, perturbation)
used in the offline study, computed on the fly at subword / word / span
level. Reuses src/attribution.py and src/aggregate.py unchanged -- this file
only adds an HTTP layer and auto-picks a word to mask.

Uses a lighter multilingual model (DistilBERT) than the offline study
(mBERT-base) so a single free-tier instance can hold the model in memory and
respond in a couple of seconds. The study's own numbers (results/report/)
were computed with mBERT-base and are unaffected by this choice.
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from attribution import compute_attributions_for_sentence, load_model  # noqa: E402
from aggregate import aggregate_sentence  # noqa: E402

LIVE_MODEL_NAME = "distilbert-base-multilingual-cased"
MAX_WORDS = 40

app = FastAPI(title="Explanation Unit Agreement -- Live Demo")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST"],
    allow_headers=["*"],
)

_tokenizer = None
_model = None


class AnalyzeRequest(BaseModel):
    text: str
    language: str


@app.on_event("startup")
def _load() -> None:
    global _tokenizer, _model
    _tokenizer, _model = load_model(LIVE_MODEL_NAME)


@app.get("/health")
def health() -> dict:
    return {"ok": _model is not None}


@app.post("/analyze")
def analyze(req: AnalyzeRequest) -> dict:
    if req.language not in {"en", "de"}:
        raise HTTPException(400, "language must be 'en' or 'de'")
    text = req.text.strip()
    if not text:
        raise HTTPException(400, "text must not be empty")
    word_count = len(text.split())
    if word_count < 3:
        raise HTTPException(400, "sentence must have at least 3 words")
    if word_count > MAX_WORDS:
        raise HTTPException(400, f"sentence must have at most {MAX_WORDS} words")

    rng = random.Random()
    try:
        record = compute_attributions_for_sentence(
            text, req.language, "live", _tokenizer, _model, rng
        )
    except StopIteration:
        raise HTTPException(
            400, "could not find a single-subword word to mask in this sentence"
        )

    try:
        aggregated = aggregate_sentence(record)
    except RuntimeError as exc:
        raise HTTPException(500, str(exc))

    return {"record": record, "aggregated": aggregated}
