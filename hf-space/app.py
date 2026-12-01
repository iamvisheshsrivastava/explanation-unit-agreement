"""Live inference demo for the explanation-unit-agreement study, served as
an interactive Gradio app on Hugging Face Spaces (ZeroGPU hardware).

A visitor types a sentence and clicks Analyze *inside this UI* -- that is
the usage pattern ZeroGPU's free quota is actually built for (one
GPU-scheduled call per visitor interaction), unlike a raw JSON API called
from an external frontend, which kept hitting ZeroGPU's anonymous/server
quota limit regardless of an HF_TOKEN secret.

attribution.py and aggregate.py are copies of src/attribution.py and
src/aggregate.py from the main repo. Uses a lighter multilingual model
(DistilBERT) than the offline study (mBERT-base); the study's own numbers
(results/report/) are unaffected by this choice.
"""

from __future__ import annotations

import random

import gradio as gr
import spaces

from attribution import compute_attributions_for_sentence, load_model
from aggregate import aggregate_sentence

LIVE_MODEL_NAME = "distilbert-base-multilingual-cased"
MAX_WORDS = 40
METHOD_LABEL = {
    "gradient_saliency": "Gradient saliency",
    "integrated_gradients": "Integrated Gradients",
    "perturbation": "Perturbation",
}

_tokenizer, _model = load_model(LIVE_MODEL_NAME)


def _word_intensities(units: list, scores: list[float]) -> dict[int, float]:
    max_abs = max((abs(s) for s in scores), default=0.0) or 1e-9
    colors: dict[int, float] = {}
    for unit, score in zip(units, scores):
        if isinstance(unit, int):
            indices = [unit]
        elif "word_index" in unit:
            indices = [unit["word_index"]]
        else:
            indices = unit["scored_word_indices"]
        intensity = abs(score) / max_abs
        for idx in indices:
            colors[idx] = max(colors.get(idx, 0.0), intensity)


    return colors


def _highlighted_html(text: str, colors: dict[int, float]) -> str:
    words = text.split(" ")
    spans = []
    for i, word in enumerate(words):
        intensity = colors.get(i, 0.0)
        spans.append(
            f'<span style="background: rgba(42,120,214,{intensity:.2f}); '
            f'padding: 1px 4px; border-radius: 4px; margin-right: 2px;">{word}</span>'
        )
    return f'<p style="line-height: 2;">{" ".join(spans)}</p>'


@spaces.GPU
def _run_attribution(text: str, language: str) -> dict:
    rng = random.Random()
    return compute_attributions_for_sentence(
        text, language, "live", _tokenizer, _model, rng
    )


def analyze(text: str, language: str, level: str):
    text = text.strip()
    if not text:
        raise gr.Error("Type a sentence first.")
    word_count = len(text.split())
    if word_count < 3:
        raise gr.Error("Sentence must have at least 3 words.")
    if word_count > MAX_WORDS:
        raise gr.Error(f"Sentence must have at most {MAX_WORDS} words.")

    lang_code = "en" if language == "English" else "de"
    level_key = level.lower()

    try:
        record = _run_attribution(text, lang_code)
    except StopIteration:
        raise gr.Error("Could not find a single-subword word to mask in this sentence.")

    aggregated = aggregate_sentence(record)
    level_data = aggregated["levels"][level_key]
    masked_word = text.split(" ")[record["masked_word_index"]]

    html_blocks = [f"<p><strong>Masked word:</strong> {masked_word}</p>"]
    for method, scores in level_data["scores"].items():
        colors = _word_intensities(level_data["units"], scores)
        html_blocks.append(f"<h4>{METHOD_LABEL[method]}</h4>")
        html_blocks.append(_highlighted_html(text, colors))
    return "\n".join(html_blocks)


with gr.Blocks(title="Explanation Unit Agreement -- Live Demo") as demo:
    gr.Markdown(
        "# Explanation Unit Agreement -- live demo\n"
        "Backend for the "
        "[explanation-unit-agreement](https://explanation-unit-agreement.vercel.app) "
        "study. Type a sentence, pick a level, and see how gradient saliency, "
        "Integrated Gradients, and perturbation importance distribute across it."
    )
    with gr.Row():
        text_input = gr.Textbox(
            label="Sentence",
            value="The committee postponed its decision until the following week.",
            lines=2,
        )
    with gr.Row():
        language_input = gr.Dropdown(["English", "German"], value="English", label="Language")
        level_input = gr.Radio(["Subword", "Word", "Span"], value="Span", label="Aggregation level")
    run_button = gr.Button("Analyze", variant="primary")
    output_html = gr.HTML()

    run_button.click(analyze, inputs=[text_input, language_input, level_input], outputs=output_html)


demo.queue()
demo.launch(server_name="0.0.0.0", server_port=7860)
