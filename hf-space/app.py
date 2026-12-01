"""Live inference API for the explanation-unit-agreement study, served on a
Hugging Face Space (Gradio SDK -- Docker Spaces require a billing account,
so the custom FastAPI routes below are mounted underneath a minimal Gradio
UI instead; gradio is pinned to a pre-SSR release so Gradio's own server
binds directly to the Space's expected port instead of going through the
newer Node SSR proxy, which otherwise collides with running uvicorn
ourselves).

Lets a visitor type any English or German sentence and see the same three
attribution methods (gradient saliency, Integrated Gradients, perturbation)
used in the offline study, computed on the fly at subword / word / span
level. attribution.py and aggregate.py are copies of src/attribution.py and
src/aggregate.py from the main repo.

Uses a lighter multilingual model (DistilBERT) than the offline study
(mBERT-base). The study's own numbers (results/report/) were computed with
mBERT-base and are unaffected by this choice.
"""

from __future__ import annotations

import random

import gradio as gr
import spaces
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from attribution import compute_attributions_for_sentence, load_model
from aggregate import aggregate_sentence

LIVE_MODEL_NAME = "distilbert-base-multilingual-cased"
MAX_WORDS = 40

_tokenizer, _model = load_model(LIVE_MODEL_NAME)

app = FastAPI(title="Explanation Unit Agreement -- Live Demo")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    text: str
    language: str


@spaces.GPU
def _run_attribution(text: str, language: str) -> dict:
    rng = random.Random()
    return compute_attributions_for_sentence(
        text, language, "live", _tokenizer, _model, rng
    )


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

    try:
        record = _run_attribution(text, req.language)
    except StopIteration:
        raise HTTPException(
            400, "could not find a single-subword word to mask in this sentence"
        )

    try:
        aggregated = aggregate_sentence(record)
    except RuntimeError as exc:
        raise HTTPException(500, str(exc))

    return {"record": record, "aggregated": aggregated}


with gr.Blocks(title="Explanation Unit Agreement -- API") as demo:
    gr.Markdown(
        "# Explanation Unit Agreement -- live inference API\n"
        "This Space serves the backend for the "
        "[explanation-unit-agreement](https://explanation-unit-agreement.vercel.app) "
        "frontend. There is no UI here -- the endpoints are `POST /analyze` "
        "and `GET /health`."
    )

app = gr.mount_gradio_app(app, demo, path="/ui")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=7860)
